import csv
import re
import sqlite3
import time
from pathlib import Path

import pandas as pd

RATING_COUNT_THRESHOLD = 50

ARTICLES = {"The", "A", "An"}

YEAR_RE = re.compile(r"^(.*)\s\((\d{4})\)\s*$")
ALT_TITLE_RE = re.compile(r"^(.*)\s(\([^()]*\))$")


def _parse_title(title: str) -> tuple[str, int | None, bool]:
    title = title.strip()

    year_match = YEAR_RE.match(title)
    if year_match:
        remaining, year = year_match.group(1), int(year_match.group(2))
    else:
        remaining, year = title, None

    alt_match = ALT_TITLE_RE.match(remaining)
    if alt_match:
        main, alt_title = alt_match.group(1), alt_match.group(2)
    else:
        main, alt_title = remaining, None

    inverted = False
    last_comma = main.rfind(",")
    if last_comma != -1:
        suffix = main[last_comma + 1:].strip()
        if suffix in ARTICLES:
            base = main[:last_comma].rstrip()
            main = f"{suffix} {base}"
            inverted = True

    if alt_title:
        main = f"{main} {alt_title}"

    return main, year, inverted


def parse_movie_title(title: str) -> tuple[str, int | None]:
    parsed_title, year, _ = _parse_title(title)
    return parsed_title, year


def load_movies(csv_path: str | Path) -> list[dict]:
    rows = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            parsed_title, year = parse_movie_title(row["title"])
            rows.append(
                {
                    "movieId": row["movieId"],
                    "title": parsed_title,
                    "year": year,
                    "genres": row["genres"],
                }
            )
    return rows


def aggregate_ratings(csv_path: str | Path, chunksize: int = 1_000_000) -> pd.DataFrame:
    rating_sum = pd.Series(dtype="float64")
    rating_count = pd.Series(dtype="int64")

    reader = pd.read_csv(
        csv_path,
        usecols=["movieId", "rating"],
        dtype={"movieId": "int32", "rating": "float32"},
        chunksize=chunksize,
    )
    for chunk in reader:
        grouped = chunk.groupby("movieId")["rating"].agg(["sum", "count"])
        rating_sum = rating_sum.add(grouped["sum"], fill_value=0)
        rating_count = rating_count.add(grouped["count"], fill_value=0)

    result = pd.DataFrame(
        {
            "average_rating": rating_sum / rating_count,
            "rating_count": rating_count.astype("int64"),
        }
    )
    result.index.name = "movieId"
    return result.reset_index()


def build_movie_dataset(
    movies_csv_path: str | Path,
    ratings_csv_path: str | Path,
    chunksize: int = 1_000_000,
) -> pd.DataFrame:
    movies_df = pd.DataFrame(load_movies(movies_csv_path))
    movies_df = movies_df.rename(columns={"title": "clean_title"})
    movies_df["movieId"] = movies_df["movieId"].astype("int32")

    ratings_df = aggregate_ratings(ratings_csv_path, chunksize=chunksize)

    merged = movies_df.merge(ratings_df, on="movieId", how="left")
    merged["rating_count"] = merged["rating_count"].fillna(0).astype("int64")

    return merged[
        ["movieId", "clean_title", "year", "genres", "average_rating", "rating_count"]
    ]


# movies / genres / movie_genres portion of Pablo's schema (Issue #10,
# db/schema.sql on origin/feature/sqlite-schema-persistence-layer, not yet
# merged). users/ratings/watchlist are that module's responsibility, not
# this loader's, so they aren't created here.
MOVIES_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS movies (
    movie_id      INTEGER PRIMARY KEY,
    tmdb_id       INTEGER,
    title         TEXT    NOT NULL,
    release_year  INTEGER,
    synopsis      TEXT,
    poster_path   TEXT,
    avg_rating    REAL,
    rating_count  INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_movies_tmdb_id ON movies (tmdb_id);

CREATE TABLE IF NOT EXISTS genres (
    genre_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name     TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS movie_genres (
    movie_id INTEGER NOT NULL,
    genre_id INTEGER NOT NULL,
    PRIMARY KEY (movie_id, genre_id),
    FOREIGN KEY (movie_id) REFERENCES movies (movie_id) ON DELETE CASCADE,
    FOREIGN KEY (genre_id) REFERENCES genres (genre_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_movie_genres_genre_id ON movie_genres (genre_id);
"""


def write_movies_to_sqlite(df: pd.DataFrame, db_path: str | Path = "data/movies.db") -> None:
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(MOVIES_SCHEMA_SQL)

        movie_rows = []
        genre_names = set()
        movie_genre_pairs = []

        for row in df.itertuples(index=False):
            movie_id = int(row.movieId)
            movie_rows.append(
                (
                    movie_id,
                    row.clean_title,
                    None if pd.isna(row.year) else int(row.year),
                    None if pd.isna(row.average_rating) else float(row.average_rating),
                    int(row.rating_count),
                )
            )
            for genre in str(row.genres).split("|"):
                genre_names.add(genre)
                movie_genre_pairs.append((movie_id, genre))

        conn.execute("BEGIN;")

        conn.executemany(
            """
            INSERT INTO movies
                (movie_id, title, release_year, avg_rating, rating_count, tmdb_id, synopsis, poster_path)
            VALUES (?, ?, ?, ?, ?, NULL, NULL, NULL)
            """,
            movie_rows,
        )

        conn.executemany(
            "INSERT OR IGNORE INTO genres (name) VALUES (?)",
            [(name,) for name in genre_names],
        )

        genre_id_by_name = dict(
            conn.execute("SELECT name, genre_id FROM genres").fetchall()
        )
        movie_genre_rows = [
            (movie_id, genre_id_by_name[name]) for movie_id, name in movie_genre_pairs
        ]
        conn.executemany(
            "INSERT OR IGNORE INTO movie_genres (movie_id, genre_id) VALUES (?, ?)",
            movie_genre_rows,
        )

        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    movies_csv = Path("data/ml-32m/movies.csv")
    ratings_csv = Path("data/ml-32m/ratings.csv")

    movies_df = pd.DataFrame(load_movies(movies_csv))
    movies_df = movies_df.rename(columns={"title": "clean_title"})
    movies_df["movieId"] = movies_df["movieId"].astype("int32")

    start = time.perf_counter()
    ratings_df = aggregate_ratings(ratings_csv, chunksize=1_000_000)
    elapsed = time.perf_counter() - start

    merged = movies_df.merge(ratings_df, on="movieId", how="left")
    merged["rating_count"] = merged["rating_count"].fillna(0).astype("int64")
    merged = merged[
        ["movieId", "clean_title", "year", "genres", "average_rating", "rating_count"]
    ]

    threshold_count = (merged["rating_count"] >= RATING_COUNT_THRESHOLD).sum()

    print(f"Total movie count: {len(merged)}")
    print(
        f"Movies meeting >= {RATING_COUNT_THRESHOLD} ratings threshold: {threshold_count}"
    )
    print(f"Ratings aggregation time: {elapsed:.2f}s")

    db_path = Path("data/movies.db")
    write_movies_to_sqlite(merged, db_path)

    verify_conn = sqlite3.connect(db_path)
    try:
        db_movie_count = verify_conn.execute("SELECT COUNT(*) FROM movies").fetchone()[0]
        db_genre_count = verify_conn.execute("SELECT COUNT(*) FROM genres").fetchone()[0]

        print(f"DB movie count: {db_movie_count}")
        print(f"DB genre count: {db_genre_count}")

        for spot_title in ["Toy Story", "Jumanji", "Grumpier Old Men"]:
            spot_row = verify_conn.execute(
                """
                SELECT m.movie_id, m.title, GROUP_CONCAT(g.name, '|')
                FROM movies m
                JOIN movie_genres mg ON mg.movie_id = m.movie_id
                JOIN genres g ON g.genre_id = mg.genre_id
                WHERE m.title LIKE ?
                GROUP BY m.movie_id
                """,
                (f"{spot_title}%",),
            ).fetchone()
            print(f"Spot-check: {spot_row}")
    finally:
        verify_conn.close()
