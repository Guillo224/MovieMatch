# Tests for src/validation/packaging.py (issue #11). Uses a temporary
# SQLite DB and a temporary poster folder, never data/movies.db or
# assets/posters/.

import zipfile

import pytest

from db.db_init import get_connection
from src.validation.packaging import ManifestBuilder, create_distribution_archive


@pytest.fixture
def connection(tmp_path):
    db_path = tmp_path / "test_movies.db"
    conn = get_connection(str(db_path))
    conn.execute(
        "INSERT INTO movies (movie_id, title, tmdb_id, synopsis, poster_path, rating_count) "
        "VALUES (1, 'Some Movie', 42, 'A synopsis.', ?, 100)",
        ((tmp_path / "posters" / "1.jpg").as_posix(),),
    )
    conn.execute("INSERT INTO genres (name) VALUES ('Comedy')")
    conn.commit()
    yield conn
    conn.close()


@pytest.fixture
def db_path(tmp_path, connection):
    return tmp_path / "test_movies.db"


@pytest.fixture
def posters_dir(tmp_path):
    directory = tmp_path / "posters"
    directory.mkdir()
    (directory / "1.jpg").write_bytes(b"fake-jpeg-bytes")
    return directory


def test_build_reports_counts_and_checksums(connection, db_path, posters_dir):
    manifest = ManifestBuilder(db_path, posters_dir, dataset_version="ml-32m").build(connection)

    assert manifest.dataset_version == "ml-32m"
    assert manifest.counts["movies"] == 1
    assert manifest.counts["genres"] == 1
    assert manifest.poster_count == 1
    assert manifest.movies_db_sha256
    assert manifest.posters_combined_sha256


def test_build_is_deterministic_for_same_inputs(connection, db_path, posters_dir):
    first = ManifestBuilder(db_path, posters_dir).build(connection)
    second = ManifestBuilder(db_path, posters_dir).build(connection)

    assert first.movies_db_sha256 == second.movies_db_sha256
    assert first.posters_combined_sha256 == second.posters_combined_sha256


def test_combined_poster_checksum_changes_when_a_file_changes(connection, db_path, posters_dir):
    before = ManifestBuilder(db_path, posters_dir).build(connection)

    (posters_dir / "1.jpg").write_bytes(b"different-bytes")
    after = ManifestBuilder(db_path, posters_dir).build(connection)

    assert before.posters_combined_sha256 != after.posters_combined_sha256


def test_write_then_verify_passes_on_unmodified_copy(connection, db_path, posters_dir, tmp_path):
    builder = ManifestBuilder(db_path, posters_dir)
    manifest = builder.build(connection)
    manifest_path = tmp_path / "manifest.json"
    builder.write(manifest, manifest_path)

    result = ManifestBuilder(db_path, posters_dir).verify(manifest_path, connection)

    assert result.passed


def test_verify_fails_when_poster_changes_after_manifest_was_written(connection, db_path, posters_dir, tmp_path):
    builder = ManifestBuilder(db_path, posters_dir)
    manifest_path = tmp_path / "manifest.json"
    builder.write(builder.build(connection), manifest_path)

    (posters_dir / "1.jpg").write_bytes(b"tampered")

    result = ManifestBuilder(db_path, posters_dir).verify(manifest_path, connection)

    assert not result.passed


def test_verify_fails_when_manifest_file_is_missing(connection, db_path, posters_dir, tmp_path):
    result = ManifestBuilder(db_path, posters_dir).verify(tmp_path / "missing.json", connection)
    assert not result.passed


def test_create_distribution_archive_contains_db_and_posters(db_path, posters_dir, tmp_path):
    archive_path = tmp_path / "dist" / "moviematch-data-ml-32m.zip"

    create_distribution_archive(db_path, posters_dir, archive_path)

    assert archive_path.exists()
    with zipfile.ZipFile(archive_path) as archive:
        names = archive.namelist()
    assert "test_movies.db" in names
    assert "posters/1.jpg" in names
