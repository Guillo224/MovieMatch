import sqlite3
from pathlib import Path

import pandas as pd

from db.db_init import DEFAULT_DB_PATH, get_connection
from src.data_loader import RATING_COUNT_THRESHOLD

DEFAULT_LINKS_CSV = Path("data/ml-32m/links.csv")
REPORT_DIR = Path("data/reports")
REPORT_PATH = REPORT_DIR / "tmdb_reconciliation_report.txt"
UNMATCHED_CSV_PATH = REPORT_DIR / "unmatched_titles.csv"


def load_links(csv_path: str | Path) -> pd.DataFrame:
    return pd.read_csv(
        csv_path,
        dtype={"movieId": "int32", "imdbId": "string", "tmdbId": "Int64"},
    )


def build_eligible_movies(
    conn: sqlite3.Connection, threshold: int = RATING_COUNT_THRESHOLD
) -> pd.DataFrame:
    df = pd.read_sql_query(
        "SELECT movie_id, title, rating_count FROM movies WHERE rating_count >= ?",
        conn,
        params=(threshold,),
    )
    return df.rename(columns={"movie_id": "movieId"})


def reconcile_tmdb_ids(
    eligible_df: pd.DataFrame, links_df: pd.DataFrame
) -> tuple[pd.DataFrame, dict]:
    merged = eligible_df.merge(
        links_df[["movieId", "imdbId", "tmdbId"]], on="movieId", how="left"
    )

    invalid_mask = merged["tmdbId"].notna() & (merged["tmdbId"] <= 0)
    invalid_count = int(invalid_mask.sum())
    merged.loc[invalid_mask, "tmdbId"] = pd.NA

    has_match = merged["tmdbId"].notna()
    tmdb_id_counts = merged.loc[has_match, "tmdbId"].value_counts()
    duplicate_tmdb_ids = sorted(tmdb_id_counts[tmdb_id_counts > 1].index.tolist())

    stats = {
        "total_eligible": len(merged),
        "matched": int(has_match.sum()),
        "unmatched": int((~has_match).sum()),
        "invalid_tmdb_id_count": invalid_count,
        "duplicate_tmdb_id_count": len(duplicate_tmdb_ids),
        "duplicate_tmdb_ids": duplicate_tmdb_ids,
    }
    return merged, stats


def write_report(stats: dict, report_path: str | Path = REPORT_PATH) -> None:
    report_path = Path(report_path)
    report_path.parent.mkdir(parents=True, exist_ok=True)

    lines = [
        "TMDB Reconciliation Report",
        f"Total eligible movies (rating_count >= {RATING_COUNT_THRESHOLD}): {stats['total_eligible']}",
        f"Matched to a tmdbId: {stats['matched']}",
        f"Unmatched (no tmdbId in links.csv): {stats['unmatched']}",
        f"Invalid tmdbId values discarded (<= 0): {stats['invalid_tmdb_id_count']}",
        f"Duplicate tmdbIds (shared by more than one movie): {stats['duplicate_tmdb_id_count']}",
    ]
    if stats["duplicate_tmdb_ids"]:
        lines.append(
            "Duplicate tmdbId values: "
            + ", ".join(str(v) for v in stats["duplicate_tmdb_ids"])
        )
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_unmatched_csv(
    merged: pd.DataFrame, csv_path: str | Path = UNMATCHED_CSV_PATH
) -> None:
    csv_path = Path(csv_path)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    unmatched = merged.loc[
        merged["tmdbId"].isna(), ["movieId", "title", "rating_count", "imdbId"]
    ]
    unmatched.to_csv(csv_path, index=False)


def update_movies_tmdb_ids(conn: sqlite3.Connection, merged: pd.DataFrame) -> int:
    rows = [
        (
            None if pd.isna(row.tmdbId) else int(row.tmdbId),
            int(row.movieId),
        )
        for row in merged.itertuples(index=False)
    ]

    before = conn.total_changes
    conn.execute("BEGIN;")
    try:
        conn.executemany(
            "UPDATE movies SET tmdb_id = ? WHERE movie_id = ?",
            rows,
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return conn.total_changes - before


def main() -> None:
    conn = get_connection(DEFAULT_DB_PATH)
    try:
        eligible = build_eligible_movies(conn)
        links_df = load_links(DEFAULT_LINKS_CSV)
        merged, stats = reconcile_tmdb_ids(eligible, links_df)

        write_report(stats)
        write_unmatched_csv(merged)

        print(f"Total eligible movies: {stats['total_eligible']}")
        print(f"Matched: {stats['matched']}")
        print(f"Unmatched: {stats['unmatched']}")
        if stats["invalid_tmdb_id_count"]:
            print(f"Invalid tmdbId values discarded: {stats['invalid_tmdb_id_count']}")
        if stats["duplicate_tmdb_id_count"]:
            print(
                f"Warning: {stats['duplicate_tmdb_id_count']} tmdbId(s) shared by "
                "multiple movies - see the report for details."
            )

        updated = update_movies_tmdb_ids(conn, merged)
        print(f"Updated {updated} row(s) in movies (db_path={DEFAULT_DB_PATH}).")
        if updated != stats["total_eligible"]:
            print(
                f"Warning: expected to update {stats['total_eligible']} rows but "
                f"updated {updated} - some eligible movie_ids may be missing from "
                "the movies table (has the issue #8 loader been run?)."
            )
    finally:
        conn.close()


if __name__ == "__main__":
    main()
