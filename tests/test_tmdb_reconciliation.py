import pandas as pd

from db.db_init import get_connection
from src.tmdb_reconciliation import (
    build_eligible_movies,
    load_links,
    reconcile_tmdb_ids,
    update_movies_tmdb_ids,
    write_unmatched_csv,
)


def _insert_movie(conn, movie_id, title, rating_count):
    conn.execute(
        "INSERT INTO movies (movie_id, title, rating_count) VALUES (?, ?, ?)",
        (movie_id, title, rating_count),
    )
    conn.commit()


def _write_links_csv(path, rows):
    path.write_text(
        "movieId,imdbId,tmdbId\n"
        + "\n".join(rows)
        + "\n",
        encoding="utf-8",
    )
    return path


def test_load_links_preserves_leading_zeros_and_nullable_tmdb_id(tmp_path):
    csv_path = _write_links_csv(
        tmp_path / "links.csv",
        ["1,0114709,862", "2,0113497,"],
    )

    df = load_links(csv_path)

    assert df.loc[df["movieId"] == 1, "imdbId"].iloc[0] == "0114709"
    assert df.loc[df["movieId"] == 2, "tmdbId"].isna().iloc[0]
    assert str(df["tmdbId"].dtype) == "Int64"


def test_build_eligible_movies_filters_by_threshold(tmp_path):
    database = tmp_path / "test_movies.db"
    conn = get_connection(database)
    _insert_movie(conn, 1, "Popular Movie", 100)
    _insert_movie(conn, 2, "Obscure Movie", 3)

    eligible = build_eligible_movies(conn, threshold=50)

    assert list(eligible["movieId"]) == [1]
    assert eligible.iloc[0]["title"] == "Popular Movie"
    conn.close()


def test_reconcile_marks_matched_and_unmatched():
    eligible = pd.DataFrame(
        {"movieId": [1, 2], "title": ["A", "B"], "rating_count": [100, 60]}
    )
    links = pd.DataFrame(
        {
            "movieId": pd.array([1], dtype="int32"),
            "imdbId": pd.array(["0114709"], dtype="string"),
            "tmdbId": pd.array([862], dtype="Int64"),
        }
    )

    merged, stats = reconcile_tmdb_ids(eligible, links)

    assert stats["total_eligible"] == 2
    assert stats["matched"] == 1
    assert stats["unmatched"] == 1
    assert merged.loc[merged["movieId"] == 2, "tmdbId"].isna().iloc[0]


def test_reconcile_discards_non_positive_tmdb_id():
    eligible = pd.DataFrame({"movieId": [1], "title": ["A"], "rating_count": [100]})
    links = pd.DataFrame(
        {
            "movieId": pd.array([1], dtype="int32"),
            "imdbId": pd.array(["0114709"], dtype="string"),
            "tmdbId": pd.array([-1], dtype="Int64"),
        }
    )

    merged, stats = reconcile_tmdb_ids(eligible, links)

    assert stats["invalid_tmdb_id_count"] == 1
    assert stats["matched"] == 0
    assert merged.loc[0, "tmdbId"] is pd.NA or pd.isna(merged.loc[0, "tmdbId"])


def test_reconcile_detects_duplicate_tmdb_ids_and_keeps_the_value():
    eligible = pd.DataFrame(
        {"movieId": [1, 2], "title": ["A", "B"], "rating_count": [100, 60]}
    )
    links = pd.DataFrame(
        {
            "movieId": pd.array([1, 2], dtype="int32"),
            "imdbId": pd.array(["0114709", "0113497"], dtype="string"),
            "tmdbId": pd.array([862, 862], dtype="Int64"),
        }
    )

    merged, stats = reconcile_tmdb_ids(eligible, links)

    assert stats["duplicate_tmdb_id_count"] == 1
    assert stats["duplicate_tmdb_ids"] == [862]
    assert stats["matched"] == 2
    assert list(merged["tmdbId"]) == [862, 862]


def test_update_movies_tmdb_ids_writes_and_is_rerunnable(tmp_path):
    database = tmp_path / "test_movies.db"
    conn = get_connection(database)
    _insert_movie(conn, 1, "A", 100)
    _insert_movie(conn, 2, "B", 60)

    merged = pd.DataFrame(
        {
            "movieId": [1, 2],
            "title": ["A", "B"],
            "rating_count": [100, 60],
            "imdbId": pd.array(["0114709", None], dtype="string"),
            "tmdbId": pd.array([862, None], dtype="Int64"),
        }
    )

    updated_first = update_movies_tmdb_ids(conn, merged)
    updated_second = update_movies_tmdb_ids(conn, merged)

    row = conn.execute("SELECT tmdb_id FROM movies WHERE movie_id = 1").fetchone()
    unmatched_row = conn.execute(
        "SELECT tmdb_id FROM movies WHERE movie_id = 2"
    ).fetchone()
    columns = {r[1] for r in conn.execute("PRAGMA table_info(movies)")}

    assert updated_first == 2
    assert updated_second == 2
    assert row == (862,)
    assert unmatched_row == (None,)
    assert "imdb_id" not in columns
    conn.close()


def test_write_unmatched_csv_keeps_imdb_id_column(tmp_path):
    merged = pd.DataFrame(
        {
            "movieId": [1, 2],
            "title": ["A", "B"],
            "rating_count": [100, 60],
            "imdbId": pd.array(["0114709", "0113497"], dtype="string"),
            "tmdbId": pd.array([862, None], dtype="Int64"),
        }
    )
    csv_path = tmp_path / "unmatched_titles.csv"

    write_unmatched_csv(merged, csv_path)

    unmatched = pd.read_csv(csv_path, dtype={"imdbId": "string"})
    assert list(unmatched.columns) == ["movieId", "title", "rating_count", "imdbId"]
    assert unmatched.iloc[0]["movieId"] == 2
    assert unmatched.iloc[0]["imdbId"] == "0113497"
