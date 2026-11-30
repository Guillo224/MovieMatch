# Tests for src/validation/packaging.py (issue #11). Uses a temporary
# SQLite DB and a temporary poster folder, never data/movies.db or
# assets/posters/.

import sqlite3
import zipfile

import pytest

from db.db_init import get_connection
from src.validation.packaging import (
    ManifestBuilder,
    create_catalog_only_copy,
    create_distribution_archive,
)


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
    assert manifest.catalog_content_sha256
    assert manifest.posters_combined_sha256


def test_build_is_deterministic_for_same_inputs(connection, db_path, posters_dir):
    first = ManifestBuilder(db_path, posters_dir).build(connection)
    second = ManifestBuilder(db_path, posters_dir).build(connection)

    assert first.catalog_content_sha256 == second.catalog_content_sha256
    assert first.posters_combined_sha256 == second.posters_combined_sha256


def test_catalog_content_checksum_changes_when_a_movie_changes(connection, db_path, posters_dir):
    before = ManifestBuilder(db_path, posters_dir).build(connection)

    connection.execute("UPDATE movies SET title = 'A Different Title' WHERE movie_id = 1")
    connection.commit()
    after = ManifestBuilder(db_path, posters_dir).build(connection)

    assert before.catalog_content_sha256 != after.catalog_content_sha256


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


def test_verify_still_passes_after_teammate_creates_account_and_rates_a_movie(
    connection, db_path, posters_dir, tmp_path
):
    # A whole-file hash would fail here: creating a user and rating a movie
    # still writes to movies.db on disk, even though neither touches the
    # catalog tables the checksum is actually meant to cover.
    builder = ManifestBuilder(db_path, posters_dir)
    manifest_path = tmp_path / "manifest.json"
    builder.write(builder.build(connection), manifest_path)

    connection.execute(
        "INSERT INTO users (username, password_hash, password_salt) VALUES ('teammate', 'h', 's')"
    )
    connection.execute("INSERT INTO ratings (user_id, movie_id, rating) VALUES (1, 1, 4.5)")
    connection.commit()

    result = ManifestBuilder(db_path, posters_dir).verify(manifest_path, connection)

    assert result.passed


def test_verify_fails_when_manifest_file_is_missing(connection, db_path, posters_dir, tmp_path):
    result = ManifestBuilder(db_path, posters_dir).verify(tmp_path / "missing.json", connection)
    assert not result.passed


def test_create_distribution_archive_mirrors_project_root_layout(db_path, posters_dir, tmp_path):
    # Arcnames must match the real project layout (data/movies.db,
    # assets/posters/...) so the archive can be unzipped directly at the
    # project root, with no manual moving of files afterward.
    archive_path = tmp_path / "dist" / "moviematch-data-ml-32m.zip"

    create_distribution_archive(db_path, posters_dir, [], archive_path)

    assert archive_path.exists()
    with zipfile.ZipFile(archive_path) as archive:
        names = archive.namelist()
    assert "data/movies.db" in names
    assert "assets/posters/1.jpg" in names


def test_create_distribution_archive_bundles_report_files(db_path, posters_dir, tmp_path):
    # Without these, a teammate's own "validate" run would see every known/
    # accepted gap (unmatched titles, TMDB 404s) as an unexplained failure.
    report_path = tmp_path / "unmatched_titles.csv"
    report_path.write_text("movieId,title\n1,Some Movie\n", encoding="utf-8")
    archive_path = tmp_path / "dist" / "moviematch-data-ml-32m.zip"

    create_distribution_archive(db_path, posters_dir, [report_path], archive_path)

    with zipfile.ZipFile(archive_path) as archive:
        names = archive.namelist()
    assert "data/reports/unmatched_titles.csv" in names


def test_create_distribution_archive_skips_missing_report_files(db_path, posters_dir, tmp_path):
    archive_path = tmp_path / "dist" / "moviematch-data-ml-32m.zip"

    create_distribution_archive(db_path, posters_dir, [tmp_path / "does_not_exist.csv"], archive_path)

    with zipfile.ZipFile(archive_path) as archive:
        names = archive.namelist()
    assert not any("does_not_exist" in name for name in names)


def test_create_catalog_only_copy_strips_personal_data(db_path, tmp_path):
    conn = get_connection(str(db_path))
    conn.execute("INSERT INTO users (username, password_hash, password_salt) VALUES ('tester', 'h', 's')")
    conn.commit()
    conn.close()

    dest_path = tmp_path / "catalog_only.db"
    create_catalog_only_copy(db_path, dest_path)

    check_conn = sqlite3.connect(dest_path)
    try:
        assert check_conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0
        assert check_conn.execute("SELECT COUNT(*) FROM movies").fetchone()[0] == 1
    finally:
        check_conn.close()


def test_create_catalog_only_copy_leaves_original_database_untouched(db_path, tmp_path):
    conn = get_connection(str(db_path))
    conn.execute("INSERT INTO users (username, password_hash, password_salt) VALUES ('tester', 'h', 's')")
    conn.commit()
    conn.close()

    create_catalog_only_copy(db_path, tmp_path / "catalog_only.db")

    check_conn = sqlite3.connect(db_path)
    try:
        assert check_conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1
    finally:
        check_conn.close()


def _tables_referencing_users(conn):
    # Found from the schema itself, not a fixed list, so a table added
    # later is checked too.
    tables = [
        row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
    ]
    return {
        table
        for table in tables
        if any(fk[2] == "users" for fk in conn.execute(f'PRAGMA foreign_key_list("{table}")'))
    }


def test_create_catalog_only_copy_empties_every_table_that_references_users(db_path, tmp_path):
    # Arrange: one account with data in every user table, plus a table the
    # strip list does not name, standing in for one added in the future.
    conn = get_connection(str(db_path))
    conn.execute("INSERT INTO users (username, password_hash, password_salt) VALUES ('tester', 'h', 's')")
    conn.execute("INSERT INTO ratings (user_id, movie_id, rating) VALUES (1, 1, 4.5)")
    conn.execute("INSERT INTO watchlist (user_id, movie_id) VALUES (1, 1)")
    conn.execute("INSERT INTO user_favorite_genres (user_id, genre_name) VALUES (1, 'Comedy')")
    conn.execute(
        "CREATE TABLE future_user_notes (user_id INTEGER NOT NULL, note TEXT, "
        "FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE CASCADE)"
    )
    conn.execute("INSERT INTO future_user_notes (user_id, note) VALUES (1, 'private')")
    conn.commit()
    conn.close()
    dest_path = tmp_path / "catalog_only.db"

    # Act
    create_catalog_only_copy(db_path, dest_path)

    # Assert
    check_conn = sqlite3.connect(dest_path)
    try:
        user_tables = _tables_referencing_users(check_conn)
        assert {"ratings", "watchlist", "user_favorite_genres", "future_user_notes"} <= user_tables
        for table in user_tables | {"users"}:
            assert check_conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0] == 0, table
        assert check_conn.execute("SELECT COUNT(*) FROM movies").fetchone()[0] == 1
    finally:
        check_conn.close()
