"""
packaging.py - Builds and verifies the local-asset manifest, and creates the
distributable archive (issue #11).

movies.db and assets/posters/ stay out of git (too large; see .gitignore).
data/manifest.json is committed instead: it records enough checksums for a
teammate who received the archive out-of-band to confirm their unzipped copy
matches what the dev team packaged, without committing the assets
themselves. The movies.db checksum is a hash of catalog content (movies,
genres, movie_genres), not of the file's raw bytes - the file also holds
users/ratings/watchlist, which every teammate's own local use changes, so a
whole-file hash would fail verify() for anyone who has ever logged in or
rated a movie.
"""

import hashlib
import json
import shutil
import sqlite3
import zipfile
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from src.validation.checks import CheckResult, DEFAULT_RATING_COUNT_THRESHOLD

# Every table that holds account data, emptied in the catalog-only copy.
# Children first, users last. foreign_keys is also turned on for that copy,
# so ON DELETE CASCADE still empties a table added later that references
# users, even before someone remembers to list it here.
_PERSONAL_DATA_TABLES = ("ratings", "watchlist", "user_favorite_genres", "users")

# (table, ORDER BY clause) - fixed processing order and fixed row order, so
# the same catalog content always hashes to the same value. Every catalog
# table goes here; _PERSONAL_DATA_TABLES above is deliberately excluded.
_CATALOG_TABLES = (
    ("genres", "genre_id"),
    ("movies", "movie_id"),
    ("movie_genres", "movie_id, genre_id"),
)

_HASH_CHUNK_SIZE = 1024 * 1024


@dataclass
class ManifestData:
    dataset_version: str
    generated_at: str
    movies_db_path: str
    movies_db_size_bytes: int
    catalog_content_sha256: str
    posters_dir_path: str
    poster_count: int
    posters_total_size_bytes: int
    posters_combined_sha256: str
    counts: dict[str, int]


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(_HASH_CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _catalog_content_sha256(connection: sqlite3.Connection) -> str:
    """Hash of catalog table content only (genres, movies, movie_genres),
    independent of the SQLite file's own bytes - so personal data written
    to users/ratings/watchlist afterward never changes this value.

    Rows are read in a fixed order (by primary key) and serialized with
    repr(), which escapes any delimiter characters that might appear inside
    a title, so no separator-collision risk between rows or columns.
    """
    digest = hashlib.sha256()
    for table, order_by in _CATALOG_TABLES:
        rows = connection.execute(f"SELECT * FROM {table} ORDER BY {order_by}").fetchall()
        for row in rows:
            digest.update(repr(tuple(row)).encode("utf-8"))
        digest.update(f"--end:{table}--".encode("utf-8"))
    return digest.hexdigest()


def _posters_fingerprint(posters_dir: Path) -> tuple[str, int, int]:
    """One combined sha256 over every poster file, plus count and total size.

    Hashing each file individually and folding the hashes together (in
    sorted filename order, so the result is deterministic) means any single
    changed/missing/added poster changes the combined hash, without storing
    15,000+ individual checksums in the manifest.
    """
    files = sorted(posters_dir.glob("*")) if posters_dir.is_dir() else []
    combined = hashlib.sha256()
    total_size = 0
    for path in files:
        if not path.is_file():
            continue
        file_hash = _sha256_file(path)
        combined.update(f"{path.name}:{file_hash}\n".encode("utf-8"))
        total_size += path.stat().st_size
    return combined.hexdigest(), len(files), total_size


def _counts(connection: sqlite3.Connection, rating_count_threshold: int) -> dict[str, int]:
    def scalar(query: str, params: tuple = ()) -> int:
        return connection.execute(query, params).fetchone()[0]

    threshold = (rating_count_threshold,)
    return {
        "movies": scalar("SELECT COUNT(*) FROM movies"),
        "genres": scalar("SELECT COUNT(*) FROM genres"),
        "eligible_movies": scalar("SELECT COUNT(*) FROM movies WHERE rating_count >= ?", threshold),
        "eligible_with_tmdb_id": scalar(
            "SELECT COUNT(*) FROM movies WHERE rating_count >= ? AND tmdb_id IS NOT NULL", threshold
        ),
        "eligible_with_synopsis": scalar(
            "SELECT COUNT(*) FROM movies WHERE rating_count >= ? AND synopsis IS NOT NULL", threshold
        ),
        "eligible_with_poster": scalar(
            "SELECT COUNT(*) FROM movies WHERE rating_count >= ? AND poster_path IS NOT NULL", threshold
        ),
    }


class ManifestBuilder:
    def __init__(
        self,
        db_path: Path,
        posters_dir: Path,
        dataset_version: str = "ml-32m",
        rating_count_threshold: int = DEFAULT_RATING_COUNT_THRESHOLD,
    ):
        self._db_path = Path(db_path)
        self._posters_dir = Path(posters_dir)
        self._dataset_version = dataset_version
        self._threshold = rating_count_threshold

    def build(self, connection: sqlite3.Connection) -> ManifestData:
        posters_hash, poster_count, posters_size = _posters_fingerprint(self._posters_dir)
        return ManifestData(
            dataset_version=self._dataset_version,
            generated_at=datetime.now(timezone.utc).isoformat(),
            movies_db_path=self._db_path.as_posix(),
            movies_db_size_bytes=self._db_path.stat().st_size,
            catalog_content_sha256=_catalog_content_sha256(connection),
            posters_dir_path=self._posters_dir.as_posix(),
            poster_count=poster_count,
            posters_total_size_bytes=posters_size,
            posters_combined_sha256=posters_hash,
            counts=_counts(connection, self._threshold),
        )

    def write(self, manifest: ManifestData, path: Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(asdict(manifest), indent=2), encoding="utf-8")

    def verify(self, manifest_path: Path, connection: sqlite3.Connection) -> CheckResult:
        """Recomputes checksums for the local db_path/posters_dir and compares
        them against a previously committed manifest - what a teammate runs
        after unzipping the distributed archive."""
        manifest_path = Path(manifest_path)
        if not manifest_path.exists():
            return CheckResult(
                name="manifest_verification",
                passed=False,
                details=f"No manifest found at {manifest_path}.",
            )

        committed = json.loads(manifest_path.read_text(encoding="utf-8"))
        current = self.build(connection)

        mismatches = []
        if current.catalog_content_sha256 != committed["catalog_content_sha256"]:
            mismatches.append("catalog content checksum differs")
        if current.posters_combined_sha256 != committed["posters_combined_sha256"]:
            mismatches.append("posters checksum differs")
        if current.poster_count != committed["poster_count"]:
            mismatches.append(f"poster count differs (local={current.poster_count}, manifest={committed['poster_count']})")

        passed = not mismatches
        details = "Local assets match the committed manifest." if passed else "; ".join(mismatches)
        return CheckResult(name="manifest_verification", passed=passed, details=details)


def create_catalog_only_copy(source_db_path: Path, dest_path: Path) -> None:
    """Copies the SQLite file with personal data (accounts, ratings,
    watchlist, favorite genres) stripped from the copy. The distributed asset is the shared
    MovieLens/TMDB catalog - never whatever test accounts a developer's own
    local database happens to have accumulated."""
    source_db_path = Path(source_db_path)
    dest_path = Path(dest_path)
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source_db_path, dest_path)

    connection = sqlite3.connect(dest_path)
    try:
        # Off by default in SQLite, per connection: without it, deleting
        # users would leave the rows of its child tables behind.
        connection.execute("PRAGMA foreign_keys = ON")
        for table in _PERSONAL_DATA_TABLES:
            connection.execute(f"DELETE FROM {table}")
        connection.commit()
        connection.execute("VACUUM")
    finally:
        connection.close()


def create_distribution_archive(
    db_path: Path,
    posters_dir: Path,
    report_files: list[Path],
    output_path: Path,
    db_arcname: str = "data/movies.db",
    posters_arcname_dir: str = "assets/posters",
    reports_arcname_dir: str = "data/reports",
) -> Path:
    """Zips movies.db, every poster file, and the given report files into one
    archive for out-of-band distribution (e.g. a shared-drive link) - this
    archive is gitignored, only data/manifest.json is committed.

    Arcnames default to the project's own layout (data/movies.db,
    assets/posters/...) so the archive can be unzipped directly at the
    project root. The report files (unmatched_titles.csv,
    tmdb_enrichment_progress.csv) are what let a teammate run "validate", not
    just "verify", on their own copy - without them every known/accepted
    gap would look like a failure.
    """
    db_path = Path(db_path)
    posters_dir = Path(posters_dir)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.write(db_path, arcname=db_arcname)
        if posters_dir.is_dir():
            for poster_path in sorted(posters_dir.glob("*")):
                if poster_path.is_file():
                    archive.write(poster_path, arcname=f"{posters_arcname_dir}/{poster_path.name}")
        for report_path in report_files:
            report_path = Path(report_path)
            if report_path.exists():
                archive.write(report_path, arcname=f"{reports_arcname_dir}/{report_path.name}")
    return output_path
