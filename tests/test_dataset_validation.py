# Tests for src/validation/checks.py and the validator/report that run them
# (issue #11). Every test uses a temporary SQLite DB and a temporary poster
# folder, never data/movies.db or assets/posters/.

from pathlib import Path

import pytest

from db.db_init import get_connection
from src.validation.checks import (
    DataSanityCheck,
    IntegrityCheck,
    MetadataCompletenessCheck,
    PlaceholderPosterCheck,
    PosterAssetCheck,
    RowCountCheck,
    TmdbMappingCheck,
)
from src.validation.report import render_console, write_json
from src.validation.validator import DatasetValidator


@pytest.fixture
def connection(tmp_path):
    conn = get_connection(str(tmp_path / "test_movies.db"))
    yield conn
    conn.close()


def _insert_movie(
    connection,
    movie_id,
    title="Some Movie",
    tmdb_id=None,
    release_year=2000,
    synopsis=None,
    poster_path=None,
    avg_rating=4.0,
    rating_count=100,
):
    connection.execute(
        """
        INSERT INTO movies (movie_id, tmdb_id, title, release_year, synopsis,
                             poster_path, avg_rating, rating_count)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (movie_id, tmdb_id, title, release_year, synopsis, poster_path, avg_rating, rating_count),
    )
    connection.commit()


def _write_csv(path: Path, header: str, rows: list[str]) -> Path:
    path.write_text(header + "\n" + "\n".join(rows) + ("\n" if rows else ""), encoding="utf-8")
    return path


# ---------- IntegrityCheck ----------


def test_integrity_check_passes_on_fresh_database(connection):
    result = IntegrityCheck().run(connection)
    assert result.passed


# ---------- RowCountCheck ----------


def test_row_count_check_passes_with_data(connection):
    _insert_movie(connection, 1)
    connection.execute("INSERT INTO genres (name) VALUES ('Comedy')")
    connection.commit()

    result = RowCountCheck().run(connection)

    assert result.passed
    assert result.counts["movies"] == 1


def test_row_count_check_fails_on_empty_movies_table(connection):
    result = RowCountCheck().run(connection)
    assert not result.passed


# ---------- TmdbMappingCheck ----------


def test_tmdb_mapping_check_passes_when_gap_is_known_unmatched(connection, tmp_path):
    _insert_movie(connection, 1, tmdb_id=None, rating_count=100)
    unmatched_csv = _write_csv(tmp_path / "unmatched_titles.csv", "movieId,title", ["1,Some Movie"])

    result = TmdbMappingCheck(unmatched_csv).run(connection)

    assert result.passed
    assert result.counts["unexpected_missing_tmdb_id"] == 0


def test_tmdb_mapping_check_fails_on_unexplained_gap(connection, tmp_path):
    _insert_movie(connection, 1, tmdb_id=None, rating_count=100)
    unmatched_csv = tmp_path / "unmatched_titles.csv"  # does not exist -> no known exceptions

    result = TmdbMappingCheck(unmatched_csv).run(connection)

    assert not result.passed
    assert result.counts["unexpected_missing_tmdb_id"] == 1


def test_tmdb_mapping_check_ignores_movies_below_threshold(connection, tmp_path):
    _insert_movie(connection, 1, tmdb_id=None, rating_count=10)
    unmatched_csv = tmp_path / "unmatched_titles.csv"

    result = TmdbMappingCheck(unmatched_csv, rating_count_threshold=50).run(connection)

    assert result.passed


# ---------- MetadataCompletenessCheck ----------


def test_metadata_completeness_check_passes_when_gap_is_known_not_found(connection, tmp_path):
    _insert_movie(connection, 1, tmdb_id=999, synopsis=None, poster_path=None, rating_count=100)
    progress_csv = _write_csv(
        tmp_path / "progress.csv", "movie_id,tmdb_id,status,timestamp", ["1,999,not_found,2026-01-01T00:00:00Z"]
    )

    result = MetadataCompletenessCheck(progress_csv).run(connection)

    assert result.passed
    assert result.counts["unexpected_missing_synopsis"] == 0


def test_metadata_completeness_check_fails_on_unexplained_gap(connection, tmp_path):
    _insert_movie(connection, 1, tmdb_id=999, synopsis=None, poster_path=None, rating_count=100)
    progress_csv = tmp_path / "progress.csv"  # no record at all for movie 1

    result = MetadataCompletenessCheck(progress_csv).run(connection)

    assert not result.passed
    assert result.counts["unexpected_missing_synopsis"] == 1


def test_metadata_completeness_check_accepts_poster_missing_on_tmdb(connection, tmp_path):
    # Enrichment succeeded (synopsis present) but TMDB had no poster image
    # for this title - a real, recurring case (FR-07), never a failure.
    _insert_movie(connection, 1, tmdb_id=999, synopsis="A synopsis.", poster_path=None, rating_count=100)
    progress_csv = tmp_path / "progress.csv"  # no record needed for this case

    result = MetadataCompletenessCheck(progress_csv).run(connection)

    assert result.passed
    assert result.counts["accepted_missing_poster_only"] == 1


# ---------- PosterAssetCheck ----------


@pytest.fixture
def posters_dir(tmp_path):
    directory = tmp_path / "posters"
    directory.mkdir()
    return directory


def _write_valid_jpeg(path: Path) -> None:
    from PIL import Image

    Image.new("RGB", (4, 4), color="red").save(path, format="JPEG")


def test_poster_asset_check_passes_when_file_exists_and_opens(connection, posters_dir):
    poster_path = posters_dir / "1.jpg"
    _write_valid_jpeg(poster_path)
    _insert_movie(connection, 1, poster_path=poster_path.as_posix())

    result = PosterAssetCheck(posters_dir).run(connection)

    assert result.passed
    assert result.counts["missing_files"] == 0
    assert result.counts["corrupt_files"] == 0


def test_poster_asset_check_fails_on_missing_file(connection, posters_dir):
    _insert_movie(connection, 1, poster_path=(posters_dir / "missing.jpg").as_posix())

    result = PosterAssetCheck(posters_dir).run(connection)

    assert not result.passed
    assert result.counts["missing_files"] == 1


def test_poster_asset_check_fails_on_corrupt_file(connection, posters_dir):
    poster_path = posters_dir / "1.jpg"
    poster_path.write_bytes(b"not a real image")
    _insert_movie(connection, 1, poster_path=poster_path.as_posix())

    result = PosterAssetCheck(posters_dir).run(connection)

    assert not result.passed
    assert result.counts["corrupt_files"] == 1


def test_poster_asset_check_reports_orphans_without_failing(connection, posters_dir):
    _write_valid_jpeg(posters_dir / "999.jpg")  # no movie references it

    result = PosterAssetCheck(posters_dir).run(connection)

    assert result.passed
    assert result.counts["orphan_files"] == 1


# ---------- PlaceholderPosterCheck ----------


def test_placeholder_poster_check_passes_when_file_exists_and_opens(connection, tmp_path):
    placeholder_path = tmp_path / "placeholder_poster.jpg"
    _write_valid_jpeg(placeholder_path)

    result = PlaceholderPosterCheck(placeholder_path).run(connection)

    assert result.passed


def test_placeholder_poster_check_fails_when_file_is_missing(connection, tmp_path):
    result = PlaceholderPosterCheck(tmp_path / "placeholder_poster.jpg").run(connection)

    assert not result.passed
    assert "not found" in result.details


def test_placeholder_poster_check_fails_on_corrupt_file(connection, tmp_path):
    placeholder_path = tmp_path / "placeholder_poster.jpg"
    placeholder_path.write_bytes(b"not a real image")

    result = PlaceholderPosterCheck(placeholder_path).run(connection)

    assert not result.passed


# ---------- DataSanityCheck ----------


def test_data_sanity_check_passes_on_valid_values(connection):
    _insert_movie(connection, 1, release_year=1999, avg_rating=3.5, rating_count=10)
    result = DataSanityCheck().run(connection)
    assert result.passed


def test_data_sanity_check_fails_on_out_of_range_rating(connection):
    _insert_movie(connection, 1, avg_rating=7.0)
    result = DataSanityCheck().run(connection)
    assert not result.passed
    assert result.counts["out_of_range_avg_rating"] == 1


def test_data_sanity_check_fails_on_implausible_year(connection):
    _insert_movie(connection, 1, release_year=1800)
    result = DataSanityCheck().run(connection)
    assert not result.passed
    assert result.counts["out_of_range_year"] == 1


# ---------- DatasetValidator / report ----------


def test_validator_runs_all_checks_and_reports_overall_failure(connection):
    # One passing check (integrity) and one failing check (empty row counts).
    validator = DatasetValidator(connection, [IntegrityCheck(), RowCountCheck()])

    report = validator.run()

    assert len(report.results) == 2
    assert not report.all_passed


def test_validator_reports_overall_pass_when_every_check_passes(connection):
    _insert_movie(connection, 1)
    connection.execute("INSERT INTO genres (name) VALUES ('Comedy')")
    connection.commit()

    validator = DatasetValidator(connection, [IntegrityCheck(), RowCountCheck()])
    report = validator.run()

    assert report.all_passed


def test_render_console_includes_each_check_status(connection):
    _insert_movie(connection, 1)
    connection.execute("INSERT INTO genres (name) VALUES ('Comedy')")
    connection.commit()
    report = DatasetValidator(connection, [IntegrityCheck(), RowCountCheck()]).run()

    text = render_console(report)

    assert "sqlite_integrity" in text
    assert "row_counts" in text
    assert "Overall: PASS" in text


def test_write_json_creates_report_file(connection, tmp_path):
    report = DatasetValidator(connection, [IntegrityCheck()]).run()
    out_path = tmp_path / "reports" / "dataset_validation_report.json"

    write_json(report, out_path)

    assert out_path.exists()
    assert "sqlite_integrity" in out_path.read_text(encoding="utf-8")
