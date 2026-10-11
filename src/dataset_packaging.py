"""
dataset_packaging.py - Validate and package local dataset assets (issue #11).

Facade over src/validation/: hides the checks/validator/report/manifest
classes behind three operations, run from the project root:

    python -m src.dataset_packaging validate
    python -m src.dataset_packaging package
    python -m src.dataset_packaging verify

"validate" is the stage that reads whatever data_loader.py (#8),
tmdb_reconciliation.py (#3) and tmdb_enrichment.py (#5) produced and reports
on it; "package" re-runs validation as a guard, then writes data/manifest.json
and an archive for out-of-band distribution; "verify" is what a teammate runs
after unzipping that archive, to confirm their copy matches the committed
manifest. movies.db and assets/posters/ are never committed (see .gitignore);
only data/manifest.json is.
"""

import argparse
import sys
from pathlib import Path

from db.db_init import get_connection
from src.validation.checks import (
    DEFAULT_RATING_COUNT_THRESHOLD,
    DataSanityCheck,
    IntegrityCheck,
    MetadataCompletenessCheck,
    PlaceholderPosterCheck,
    PosterAssetCheck,
    RowCountCheck,
    TmdbMappingCheck,
)
from src.validation.config import resolve_assets_dir, resolve_data_dir, resolve_placeholder_poster_path
from src.validation.packaging import ManifestBuilder, create_catalog_only_copy, create_distribution_archive
from src.validation.report import ValidationReport, render_console, write_json
from src.validation.validator import DatasetValidator

DATASET_VERSION = "ml-32m"

# The two pipeline report files a teammate's own "validate" run needs to
# tell known/accepted gaps apart from unexpected ones (see checks.py) - also
# what gets bundled into the distribution archive alongside movies.db.
REQUIRED_REPORT_FILENAMES = ("unmatched_titles.csv", "tmdb_enrichment_progress.csv")


def _build_checks(reports_dir: Path, posters_dir: Path, placeholder_path: Path) -> list:
    unmatched_csv, progress_csv = (reports_dir / name for name in REQUIRED_REPORT_FILENAMES)
    return [
        IntegrityCheck(),
        RowCountCheck(),
        TmdbMappingCheck(unmatched_csv),
        MetadataCompletenessCheck(progress_csv),
        PosterAssetCheck(posters_dir),
        PlaceholderPosterCheck(placeholder_path),
        DataSanityCheck(),
    ]


def validate_dataset(
    db_path: Path, posters_dir: Path, reports_dir: Path, placeholder_path: Path
) -> ValidationReport:
    connection = get_connection(str(db_path))
    try:
        validator = DatasetValidator(connection, _build_checks(reports_dir, posters_dir, placeholder_path))
        report = validator.run()
    finally:
        connection.close()

    write_json(report, reports_dir / "dataset_validation_report.json")
    print(render_console(report))
    return report


def package_dataset(
    db_path: Path,
    posters_dir: Path,
    reports_dir: Path,
    placeholder_path: Path,
    manifest_path: Path,
    archive_path: Path,
) -> ValidationReport:
    report = validate_dataset(db_path, posters_dir, reports_dir, placeholder_path)
    if not report.all_passed:
        print("Validation failed; not packaging. Fix the failing checks above first.")
        return report

    # A developer's own data/movies.db may carry local test accounts
    # (ratings, watchlist, users) from running the app manually - the
    # distributed asset is only the shared catalog, so package from a
    # stripped staging copy instead of the real working database.
    staging_db_path = archive_path.parent / "movies.db"
    create_catalog_only_copy(db_path, staging_db_path)

    connection = get_connection(str(staging_db_path))
    try:
        builder = ManifestBuilder(staging_db_path, posters_dir, DATASET_VERSION)
        manifest = builder.build(connection)
    finally:
        connection.close()
    manifest.movies_db_path = "data/movies.db"
    manifest.posters_dir_path = "assets/posters"
    builder.write(manifest, manifest_path)

    report_files = [reports_dir / name for name in REQUIRED_REPORT_FILENAMES]
    create_distribution_archive(staging_db_path, posters_dir, report_files, archive_path)
    print(f"Manifest written to {manifest_path}")
    print(f"Archive written to {archive_path}")
    return report


def verify_package(db_path: Path, posters_dir: Path, manifest_path: Path) -> bool:
    connection = get_connection(str(db_path))
    try:
        result = ManifestBuilder(db_path, posters_dir).verify(manifest_path, connection)
    finally:
        connection.close()

    status = "PASS" if result.passed else "FAIL"
    print(f"[{status}] {result.name}: {result.details}")
    return result.passed


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate/package local dataset assets (issue #11).")
    parser.add_argument("command", choices=["validate", "package", "verify"])
    args = parser.parse_args()

    data_dir = resolve_data_dir()
    assets_dir = resolve_assets_dir()
    db_path = data_dir / "movies.db"
    posters_dir = assets_dir / "posters"
    reports_dir = data_dir / "reports"
    placeholder_path = resolve_placeholder_poster_path()
    manifest_path = data_dir / "manifest.json"
    archive_path = data_dir / "dist" / f"moviematch-data-{DATASET_VERSION}.zip"

    if args.command == "validate":
        report = validate_dataset(db_path, posters_dir, reports_dir, placeholder_path)
        sys.exit(0 if report.all_passed else 1)
    elif args.command == "package":
        report = package_dataset(db_path, posters_dir, reports_dir, placeholder_path, manifest_path, archive_path)
        sys.exit(0 if report.all_passed else 1)
    else:
        ok = verify_package(db_path, posters_dir, manifest_path)
        sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
