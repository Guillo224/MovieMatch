"""
test_db_integrity.py - Issue #30, database integrity and persistence testing.

Checks the rules written in db/schema.sql directly against SQLite:
UNIQUE and PRIMARY KEY (no duplicates), FOREIGN KEY (no orphan rows),
CHECK (valid values only) and ON DELETE CASCADE. It also checks that
opening the database again keeps the data and that an older database
file gets the newer columns.

These tests use raw SQL on purpose: they test the database rules
themselves, so they still catch a problem even if a repository adds
its own validation on top.
"""

import sqlite3  # direct SQL access to test the schema rules

import pytest

from db.db_init import get_connection


@pytest.fixture
def db_path(tmp_path):
    # A fresh database file for every test, inside pytest's temporary folder.
    return str(tmp_path / "integrity_test.db")


@pytest.fixture
def conn(db_path):
    # Two users and two movies, so every test has valid rows to point at.
    connection = get_connection(db_path)
    connection.execute(
        "INSERT INTO users (user_id, username, password_hash, password_salt) "
        "VALUES (1, 'pablo', 'hash', 'salt'), (2, 'guillermo', 'hash', 'salt')"
    )
    connection.execute(
        "INSERT INTO movies (movie_id, title) VALUES (1, 'Toy Story'), (2, 'Jumanji')"
    )
    connection.execute("INSERT INTO genres (genre_id, name) VALUES (1, 'Comedy')")
    connection.commit()
    yield connection
    connection.close()


def _count(connection, table, user_id=None):
    # Counts rows in a table, optionally only for one user.
    if user_id is None:
        return connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    return connection.execute(
        f"SELECT COUNT(*) FROM {table} WHERE user_id = ?", (user_id,)
    ).fetchone()[0]

# foreign keys enable

def test_foreign_keys_are_enabled(conn):
    # SQLite ignores every FOREIGN KEY clause unless this is 1.
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1

@pytest.mark.parametrize(
    "sql",
    [
        "INSERT INTO users (username, password_hash, password_salt) VALUES ('pablo', 'h', 's')",
        "INSERT INTO users (username, password_hash, password_salt) VALUES ('PaBlo', 'h', 's')",
        "INSERT INTO genres (name) VALUES ('Comedy')",
        "INSERT INTO movies (movie_id, title) VALUES (1, 'Duplicate id')",
    ],
    ids=["duplicate_username", "duplicate_username_other_case", "duplicate_genre_name", "duplicate_movie_id"],
)
def test_unique_values_are_rejected(conn, sql):
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(sql)


@pytest.mark.parametrize(
    "table, columns, values",
    [
        ("ratings", "user_id, movie_id, rating", (1, 1, 4.0)),
        ("watchlist", "user_id, movie_id", (1, 1)),
        ("user_favorite_genres", "user_id, genre_name", (1, "Comedy")),
        ("movie_genres", "movie_id, genre_id", (1, 1)),
    ],
    ids=["rating", "watchlist", "favorite_genre", "movie_genre"],
)
def test_same_pair_cannot_be_saved_twice(conn, table, columns, values):
    placeholders = ", ".join("?" for _ in values)
    insert = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"
    conn.execute(insert, values)

    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(insert, values)


# foreign keys

@pytest.mark.parametrize(
    "sql",
    [
        "INSERT INTO ratings (user_id, movie_id, rating) VALUES (99, 1, 4.0)",
        "INSERT INTO ratings (user_id, movie_id, rating) VALUES (1, 99, 4.0)",
        "INSERT INTO watchlist (user_id, movie_id) VALUES (99, 1)",
        "INSERT INTO watchlist (user_id, movie_id) VALUES (1, 99)",
        "INSERT INTO user_favorite_genres (user_id, genre_name) VALUES (99, 'Comedy')",
        "INSERT INTO movie_genres (movie_id, genre_id) VALUES (99, 1)",
        "INSERT INTO movie_genres (movie_id, genre_id) VALUES (1, 99)",
    ],
    ids=[
        "rating_unknown_user",
        "rating_unknown_movie",
        "watchlist_unknown_user",
        "watchlist_unknown_movie",
        "favorite_genre_unknown_user",
        "movie_genre_unknown_movie",
        "movie_genre_unknown_genre",
    ],
)
def test_rows_pointing_to_missing_records_are_rejected(conn, sql):
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(sql)


def test_deleting_a_user_removes_only_that_users_data(conn):
    for user_id in (1, 2):
        conn.execute("INSERT INTO ratings (user_id, movie_id, rating) VALUES (?, 1, 4.0)", (user_id,))
        conn.execute("INSERT INTO watchlist (user_id, movie_id) VALUES (?, 2)", (user_id,))
        conn.execute("INSERT INTO user_favorite_genres (user_id, genre_name) VALUES (?, 'Comedy')", (user_id,))

    conn.execute("DELETE FROM users WHERE user_id = 1")

    for table in ("ratings", "watchlist", "user_favorite_genres"):
        assert _count(conn, table, user_id=1) == 0, f"{table} kept rows of a deleted user"
        assert _count(conn, table, user_id=2) == 1, f"{table} lost rows of another user"


def test_deleting_a_movie_removes_its_ratings_watchlist_and_genres(conn):
    conn.execute("INSERT INTO ratings (user_id, movie_id, rating) VALUES (1, 1, 4.0)")
    conn.execute("INSERT INTO watchlist (user_id, movie_id) VALUES (1, 1)")
    conn.execute("INSERT INTO movie_genres (movie_id, genre_id) VALUES (1, 1)")

    conn.execute("DELETE FROM movies WHERE movie_id = 1")

    assert _count(conn, "ratings") == 0
    assert _count(conn, "watchlist") == 0
    assert _count(conn, "movie_genres") == 0


# CHECK rules

@pytest.mark.parametrize("rating", [0.0, 0.4, 5.1, 5.5, -1.0])
def test_ratings_outside_the_scale_are_rejected(conn, rating):
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO ratings (user_id, movie_id, rating) VALUES (1, 1, ?)", (rating,)
        )


@pytest.mark.parametrize("rating", [0.5, 5.0])
def test_ratings_at_the_limits_are_accepted(conn, rating):
    conn.execute("INSERT INTO ratings (user_id, movie_id, rating) VALUES (1, 1, ?)", (rating,))
    saved = conn.execute("SELECT rating FROM ratings WHERE user_id = 1").fetchone()[0]
    assert saved == rating


def test_onboarding_flag_only_accepts_0_or_1(conn):
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE users SET onboarding_complete = 2 WHERE user_id = 1")


# persistence when the database is opened again

def test_reopening_the_database_keeps_all_data(conn, db_path):
    conn.execute("INSERT INTO ratings (user_id, movie_id, rating) VALUES (1, 1, 4.5)")
    conn.execute("INSERT INTO watchlist (user_id, movie_id) VALUES (2, 2)")
    conn.execute("INSERT INTO user_favorite_genres (user_id, genre_name) VALUES (1, 'Comedy')")
    conn.execute("UPDATE users SET onboarding_complete = 1 WHERE user_id = 1")
    conn.commit()
    conn.close()

    # get_connection() runs schema.sql and the migrations again on startup.
    reopened = get_connection(db_path)
    try:
        assert _count(reopened, "users") == 2
        assert _count(reopened, "movies") == 2
        assert reopened.execute("SELECT rating FROM ratings WHERE user_id = 1").fetchone()[0] == 4.5
        assert reopened.execute("SELECT movie_id FROM watchlist WHERE user_id = 2").fetchone()[0] == 2
        assert reopened.execute(
            "SELECT genre_name FROM user_favorite_genres WHERE user_id = 1"
        ).fetchone()[0] == "Comedy"
        assert reopened.execute(
            "SELECT onboarding_complete FROM users WHERE user_id = 1"
        ).fetchone()[0] == 1
    finally:
        reopened.close()


def test_older_database_gets_new_columns_and_keeps_its_rows(db_path):
    # Build a database the way it looked before password_salt,
    # onboarding_complete, created_at and cast_names existed.
    old = sqlite3.connect(db_path)
    old.executescript(
        """
        CREATE TABLE users (
            user_id       INTEGER PRIMARY KEY AUTOINCREMENT,
            username      TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL
        );
        CREATE TABLE movies (
            movie_id     INTEGER PRIMARY KEY,
            tmdb_id      INTEGER,
            title        TEXT NOT NULL,
            rating_count INTEGER NOT NULL DEFAULT 0
        );
        INSERT INTO users (username, password_hash) VALUES ('old_user', 'old_hash');
        INSERT INTO movies (movie_id, title) VALUES (1, 'Toy Story');
        """
    )
    old.commit()
    old.close()

    # Opening it twice also checks that the migrations do not fail when
    # the columns already exist.
    get_connection(db_path).close()
    conn = get_connection(db_path)
    try:
        user_columns = {row[1] for row in conn.execute("PRAGMA table_info(users)")}
        movie_columns = {row[1] for row in conn.execute("PRAGMA table_info(movies)")}
        assert {"password_salt", "onboarding_complete", "created_at"} <= user_columns
        assert "cast_names" in movie_columns

        # The case-insensitive username index is added to older files too.
        with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
            conn.execute(
                "INSERT INTO users (username, password_hash) VALUES ('OLD_USER', 'h')"
            )

        row = conn.execute(
            "SELECT username, password_hash, onboarding_complete FROM users"
        ).fetchone()
        assert row == ("old_user", "old_hash", 0)
        assert conn.execute("SELECT title FROM movies").fetchone()[0] == "Toy Story"
    finally:
        conn.close()