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
    PosterAssetCheck,
    RowCountCheck,
    TmdbMappingCheck,
)
from src.validation.config import resolve_assets_dir, resolve_data_dir
from src.validation.packaging import ManifestBuilder, create_distribution_archive
from src.validation.report import ValidationReport, render_console, write_json
from src.validation.validator import DatasetValidator

DATASET_VERSION = "ml-32m"


def _build_checks(reports_dir: Path, posters_dir: Path) -> list:
    return [
        IntegrityCheck(),
        RowCountCheck(),
        TmdbMappingCheck(reports_dir / "unmatched_titles.csv"),
        MetadataCompletenessCheck(reports_dir / "tmdb_enrichment_progress.csv"),
        PosterAssetCheck(posters_dir),
        DataSanityCheck(),
    ]


def validate_dataset(db_path: Path, posters_dir: Path, reports_dir: Path) -> ValidationReport:
    connection = get_connection(str(db_path))
    try:
        validator = DatasetValidator(connection, _build_checks(reports_dir, posters_dir))
        report = validator.run()
    finally:
        connection.close()

    write_json(report, reports_dir / "dataset_validation_report.json")
    print(render_console(report))
    return report


def package_dataset(
    db_path: Path, posters_dir: Path, reports_dir: Path, manifest_path: Path, archive_path: Path
) -> ValidationReport:
    report = validate_dataset(db_path, posters_dir, reports_dir)
    if not report.all_passed:
        print("Validation failed; not packaging. Fix the failing checks above first.")
        return report

    connection = get_connection(str(db_path))
    try:
        builder = ManifestBuilder(db_path, posters_dir, DATASET_VERSION)
        manifest = builder.build(connection)
    finally:
        connection.close()

    builder.write(manifest, manifest_path)
    create_distribution_archive(db_path, posters_dir, archive_path)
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
    manifest_path = data_dir / "manifest.json"
    archive_path = data_dir / "dist" / f"moviematch-data-{DATASET_VERSION}.zip"

    if args.command == "validate":
        report = validate_dataset(db_path, posters_dir, reports_dir)
        sys.exit(0 if report.all_passed else 1)
    elif args.command == "package":
        report = package_dataset(db_path, posters_dir, reports_dir, manifest_path, archive_path)
        sys.exit(0 if report.all_passed else 1)
    else:
        ok = verify_package(db_path, posters_dir, manifest_path)
        sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
