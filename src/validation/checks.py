"""
checks.py - Individual dataset validation checks (issue #11).

Each ValidationCheck reads from an injected sqlite3 connection (and, where
needed, the report files earlier pipeline stages already wrote) and returns
a CheckResult. Adding a new check means adding a new class here and listing
it in dataset_packaging.py - DatasetValidator itself never changes.
"""

import csv
import sqlite3
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from PIL import Image, UnidentifiedImageError

DEFAULT_RATING_COUNT_THRESHOLD = 50


@dataclass
class CheckResult:
    name: str
    passed: bool
    details: str
    counts: dict[str, int] = field(default_factory=dict)


class ValidationCheck(ABC):
    @abstractmethod
    def run(self, connection: sqlite3.Connection) -> CheckResult:
        raise NotImplementedError


class IntegrityCheck(ValidationCheck):
    """Confirms the SQLite file itself is not corrupt."""

    def run(self, connection: sqlite3.Connection) -> CheckResult:
        status = connection.execute("PRAGMA integrity_check").fetchone()[0]
        passed = status == "ok"
        details = "Database integrity check passed." if passed else f"Integrity check reported: {status}"
        return CheckResult(name="sqlite_integrity", passed=passed, details=details)


class RowCountCheck(ValidationCheck):
    """Sanity-checks table sizes relative to each other, not fixed totals.

    Exact totals (87,585 movies, 16,034 eligible, ...) come from a one-time
    MovieLens import and would make this check brittle against re-imports;
    the invariants below (nothing empty, eligible subset of movies, etc.)
    are what actually indicates breakage.
    """

    def __init__(self, rating_count_threshold: int = DEFAULT_RATING_COUNT_THRESHOLD):
        self._threshold = rating_count_threshold

    def run(self, connection: sqlite3.Connection) -> CheckResult:
        movies = connection.execute("SELECT COUNT(*) FROM movies").fetchone()[0]
        genres = connection.execute("SELECT COUNT(*) FROM genres").fetchone()[0]
        eligible = connection.execute(
            "SELECT COUNT(*) FROM movies WHERE rating_count >= ?", (self._threshold,)
        ).fetchone()[0]

        counts = {"movies": movies, "genres": genres, "eligible_movies": eligible}
        problems = []
        if movies == 0:
            problems.append("movies table is empty")
        if genres == 0:
            problems.append("genres table is empty")
        if eligible > movies:
            problems.append("eligible count exceeds total movie count")

        passed = not problems
        details = "Row counts look consistent." if passed else "; ".join(problems)
        return CheckResult(name="row_counts", passed=passed, details=details, counts=counts)


def _load_known_movie_ids(csv_path: Path, column: str) -> set[int]:
    if not csv_path.exists():
        return set()
    with open(csv_path, newline="", encoding="utf-8") as f:
        return {int(row[column]) for row in csv.DictReader(f)}


class TmdbMappingCheck(ValidationCheck):
    """Eligible movies should have a tmdb_id, except known reconciliation misses.

    The 14 movies that reconciliation (#3) could not match are recorded in
    unmatched_titles.csv by their own movieId - read from there instead of
    hardcoding the count, so this stays correct if the dataset is reprocessed.
    """

    def __init__(self, unmatched_csv_path: Path, rating_count_threshold: int = DEFAULT_RATING_COUNT_THRESHOLD):
        self._unmatched_csv_path = Path(unmatched_csv_path)
        self._threshold = rating_count_threshold

    def run(self, connection: sqlite3.Connection) -> CheckResult:
        known_unmatched = _load_known_movie_ids(self._unmatched_csv_path, "movieId")

        rows = connection.execute(
            "SELECT movie_id FROM movies WHERE rating_count >= ? AND tmdb_id IS NULL",
            (self._threshold,),
        ).fetchall()
        missing_ids = {row[0] for row in rows}

        unexpected = sorted(missing_ids - known_unmatched)
        counts = {
            "eligible_missing_tmdb_id": len(missing_ids),
            "known_unmatched": len(missing_ids & known_unmatched),
            "unexpected_missing_tmdb_id": len(unexpected),
        }
        passed = not unexpected
        details = (
            "All eligible movies are mapped to a tmdb_id (or a known unmatched title)."
            if passed
            else f"{len(unexpected)} eligible movie(s) lack a tmdb_id and are not in unmatched_titles.csv: {unexpected[:20]}"
        )
        return CheckResult(name="tmdb_mapping", passed=passed, details=details, counts=counts)


class MetadataCompletenessCheck(ValidationCheck):
    """Eligible+matched movies should have a synopsis, except TMDB's own 404s.

    tmdb_enrichment_progress.csv (#5) records a per-movie status; movies
    marked "not_found" (or "failed") there are an accepted gap, not a bug.
    A missing poster_path on a movie that DOES have a synopsis is a
    different, always-accepted case: enrichment succeeded but TMDB simply
    had no poster image for that title (FR-07 is exactly built around this
    - the app shows a local placeholder instead of calling TMDB at runtime).
    """

    def __init__(
        self,
        enrichment_progress_csv_path: Path,
        rating_count_threshold: int = DEFAULT_RATING_COUNT_THRESHOLD,
    ):
        self._progress_csv_path = Path(enrichment_progress_csv_path)
        self._threshold = rating_count_threshold

    def _load_accepted_gap_ids(self) -> set[int]:
        if not self._progress_csv_path.exists():
            return set()
        with open(self._progress_csv_path, newline="", encoding="utf-8") as f:
            return {
                int(row["movie_id"])
                for row in csv.DictReader(f)
                if row["status"] in ("not_found", "failed")
            }

    def run(self, connection: sqlite3.Connection) -> CheckResult:
        accepted_gaps = self._load_accepted_gap_ids()
        eligible_matched = "rating_count >= ? AND tmdb_id IS NOT NULL"

        synopsis_missing_ids = {
            row[0]
            for row in connection.execute(
                f"SELECT movie_id FROM movies WHERE {eligible_matched} AND synopsis IS NULL",
                (self._threshold,),
            ).fetchall()
        }
        poster_only_gap_count = connection.execute(
            f"SELECT COUNT(*) FROM movies WHERE {eligible_matched} AND poster_path IS NULL AND synopsis IS NOT NULL",
            (self._threshold,),
        ).fetchone()[0]

        unexpected = sorted(synopsis_missing_ids - accepted_gaps)
        counts = {
            "eligible_missing_synopsis": len(synopsis_missing_ids),
            "known_not_found_or_failed": len(synopsis_missing_ids & accepted_gaps),
            "unexpected_missing_synopsis": len(unexpected),
            "accepted_missing_poster_only": poster_only_gap_count,
        }
        passed = not unexpected
        details = (
            "All matched, eligible movies have a synopsis (or are a known TMDB 404/failure)."
            if passed
            else f"{len(unexpected)} movie(s) are missing synopsis and are not recorded as not_found/failed: {unexpected[:20]}"
        )
        return CheckResult(name="metadata_completeness", passed=passed, details=details, counts=counts)


def _image_is_corrupt(path: Path) -> bool:
    try:
        with Image.open(path) as image:
            image.verify()
        return False
    except (UnidentifiedImageError, OSError):
        return True


class PosterAssetCheck(ValidationCheck):
    """Every poster_path in the DB must exist and open as a valid image.

    Orphan files (present on disk but not referenced by any movie) are
    reported for visibility but do not fail the check - they are harmless
    leftovers, not a data-integrity problem. A corrupt/unreadable file is
    a real problem and does fail it.
    """

    def __init__(self, posters_dir: Path):
        self._posters_dir = Path(posters_dir)

    def _referenced_paths(self, connection: sqlite3.Connection) -> list[str]:
        rows = connection.execute(
            "SELECT poster_path FROM movies WHERE poster_path IS NOT NULL"
        ).fetchall()
        return [row[0] for row in rows]

    def _classify(self, referenced: list[str]) -> tuple[list[str], list[str]]:
        missing = []
        corrupt = []
        for rel_path in referenced:
            path = Path(rel_path)
            if not path.exists():
                missing.append(rel_path)
            elif _image_is_corrupt(path):
                corrupt.append(rel_path)
        return missing, corrupt

    def _find_orphans(self, referenced: list[str]) -> list[str]:
        on_disk = {p.name for p in self._posters_dir.glob("*")} if self._posters_dir.is_dir() else set()
        referenced_names = {Path(p).name for p in referenced}
        return sorted(on_disk - referenced_names)

    def _describe(self, referenced_count: int, missing: list[str], corrupt: list[str], orphan_count: int) -> str:
        problems = []
        if missing:
            problems.append(f"{len(missing)} referenced poster file(s) missing: {missing[:10]}")
        if corrupt:
            problems.append(f"{len(corrupt)} poster file(s) failed to open: {corrupt[:10]}")
        if problems:
            return "; ".join(problems)
        return f"All {referenced_count} referenced posters exist and open ({orphan_count} orphan file(s) on disk)."

    def run(self, connection: sqlite3.Connection) -> CheckResult:
        referenced = self._referenced_paths(connection)
        missing, corrupt = self._classify(referenced)
        orphans = self._find_orphans(referenced)

        counts = {
            "referenced_posters": len(referenced),
            "missing_files": len(missing),
            "corrupt_files": len(corrupt),
            "orphan_files": len(orphans),
        }
        return CheckResult(
            name="poster_assets",
            passed=not missing and not corrupt,
            details=self._describe(len(referenced), missing, corrupt, len(orphans)),
            counts=counts,
        )


class DataSanityCheck(ValidationCheck):
    """Basic value-range sanity on movies not covered by schema CHECK constraints."""

    def __init__(self, min_year: int = 1870, max_year: int | None = None):
        self._min_year = min_year
        self._max_year = max_year if max_year is not None else datetime.now().year + 1

    def run(self, connection: sqlite3.Connection) -> CheckResult:
        bad_year = connection.execute(
            "SELECT COUNT(*) FROM movies WHERE release_year IS NOT NULL AND (release_year < ? OR release_year > ?)",
            (self._min_year, self._max_year),
        ).fetchone()[0]
        bad_rating = connection.execute(
            "SELECT COUNT(*) FROM movies WHERE avg_rating IS NOT NULL AND (avg_rating < 0.5 OR avg_rating > 5.0)"
        ).fetchone()[0]
        bad_rating_count = connection.execute(
            "SELECT COUNT(*) FROM movies WHERE rating_count < 0"
        ).fetchone()[0]

        counts = {
            "out_of_range_year": bad_year,
            "out_of_range_avg_rating": bad_rating,
            "negative_rating_count": bad_rating_count,
        }
        passed = bad_year == 0 and bad_rating == 0 and bad_rating_count == 0
        details = "All year/rating values are within expected ranges." if passed else f"Out-of-range values found: {counts}"
        return CheckResult(name="data_sanity", passed=passed, details=details, counts=counts)


class PlaceholderPosterCheck(ValidationCheck):
    """The local "no poster" image (FR-07) must exist and open as a valid
    image. This is unrelated to any individual movie's poster_path - it's
    the one shared fallback image the GUI shows instead of ever calling
    TMDB at runtime. Whether/how the GUI actually displays it is out of
    scope here (a separate GUI issue); this only confirms the file itself
    is present and readable.
    """

    def __init__(self, placeholder_path: Path):
        self._placeholder_path = Path(placeholder_path)

    def run(self, connection: sqlite3.Connection) -> CheckResult:
        if not self._placeholder_path.exists():
            return CheckResult(
                name="placeholder_poster",
                passed=False,
                details=f"Placeholder poster not found at {self._placeholder_path}.",
            )
        if _image_is_corrupt(self._placeholder_path):
            return CheckResult(
                name="placeholder_poster",
                passed=False,
                details=f"Placeholder poster at {self._placeholder_path} failed to open.",
            )
        return CheckResult(
            name="placeholder_poster",
            passed=True,
            details=f"Placeholder poster exists and opens at {self._placeholder_path}.",
        )
