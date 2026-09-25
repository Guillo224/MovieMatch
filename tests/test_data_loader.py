import pandas as pd

from src.data_loader import parse_movie_title, write_movies_to_sqlite


def test_inverts_simple_trailing_article():
    assert parse_movie_title("American President, The (1995)") == (
        "The American President",
        1995,
    )


def test_inverts_with_foreign_alt_title_preserved():
    assert parse_movie_title(
        "City of Lost Children, The (Cité des enfants perdus, La) (1995)"
    ) == ("The City of Lost Children (Cité des enfants perdus, La)", 1995)


def test_does_not_invert_mid_title_article():
    assert parse_movie_title("Cry, the Beloved Country (1995)") == (
        "Cry, the Beloved Country",
        1995,
    )


def test_no_article_left_unchanged():
    assert parse_movie_title("Twelve Monkeys (a.k.a. 12 Monkeys) (1995)") == (
        "Twelve Monkeys (a.k.a. 12 Monkeys)",
        1995,
    )


def test_missing_year_returns_none():
    assert parse_movie_title("Terrible Joe Moran") == ("Terrible Joe Moran", None)


def test_write_movies_to_sqlite_uses_shared_schema(tmp_path):
    database = tmp_path / "test_movies.db"
    df = pd.DataFrame(
        {
            "movieId": [1],
            "clean_title": ["Toy Story"],
            "year": [1995],
            "genres": ["Adventure|Animation"],
            "average_rating": [3.9],
            "rating_count": [100],
        }
    )

    write_movies_to_sqlite(df, database)

    import sqlite3

    conn = sqlite3.connect(database)
    try:
        row = conn.execute(
            "SELECT movie_id, title, release_year, rating_count, tmdb_id "
            "FROM movies WHERE movie_id = 1"
        ).fetchone()
        assert row == (1, "Toy Story", 1995, 100, None)

        genre_count = conn.execute("SELECT COUNT(*) FROM genres").fetchone()[0]
        assert genre_count == 2
    finally:
        conn.close()
