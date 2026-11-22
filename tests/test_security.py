# Security tests for TC-14 (issue #32).
# - SQL injection in the catalog search (repository and service layers).
# - SQL injection in login.
# - NFR-04: the plaintext password never shows up in the logs.
# Every test gets a fresh database in tmp_path, never data/movies.db.

import logging
import sqlite3

import pytest

from db.db_init import get_connection
from src.database.movie_repository import MovieRepository
from src.database.user_repository import UserRepository
from src.models.movie import Movie
from src.services.auth_service import AuthService
from src.services.catalog_service import CatalogService

# Classic injection inputs from the TC-14 test case.
OR_TRUE = "' OR '1'='1"
DROP_TABLE = "'; DROP TABLE movies; --"
WILDCARD_COMMENT = "%' --"
SQL_PAYLOADS = [OR_TRUE, DROP_TABLE, WILDCARD_COMMENT]

# One title contains DROP_TABLE as plain text, so a correct search must
# return that movie and nothing else. A title with % and one with an
# apostrophe check that those characters are not treated as SQL either.
SAMPLE_MOVIES = [
    Movie(1, "Toy Story", 1995, rating_count=1000,
          genres=["Adventure", "Animation", "Children", "Comedy", "Fantasy"]),
    Movie(2, "Jumanji", 1995, rating_count=500,
          genres=["Adventure", "Children", "Fantasy"]),
    Movie(3, "Ocean's Eleven", 2001, rating_count=300,
          genres=["Crime", "Thriller"]),
    Movie(4, "100% Love", 2011, rating_count=60, genres=["Comedy"]),
    Movie(5, "Bobby Tables'; DROP TABLE movies; --", 2020, rating_count=55,
          genres=["Comedy"]),
]

# Titles a literal search for each payload should find.
LITERAL_MATCHES = {
    OR_TRUE: [],
    DROP_TABLE: ["Bobby Tables'; DROP TABLE movies; --"],
    WILDCARD_COMMENT: [],
}

PASSWORD = "S3cret-Pa55word!"


# ---------- fixtures ----------

@pytest.fixture
def db_path(tmp_path):
    path = tmp_path / "test_movies.db"
    get_connection(str(path)).close()
    return path


@pytest.fixture
def movie_repository(db_path):
    repository = MovieRepository(db_path)
    for movie in SAMPLE_MOVIES:
        repository.save_movie(movie)
    return repository


@pytest.fixture
def catalog(movie_repository):
    return CatalogService(movie_repository)


@pytest.fixture
def auth(db_path):
    return AuthService(UserRepository(db_path))


# ---------- helpers ----------

def titles(movies):
    return [movie.title for movie in movies]


def table_names(db_path):
    with sqlite3.connect(db_path) as connection:
        rows = connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()
    return {row[0] for row in rows}


def count_rows(db_path, table):
    # table is always a fixed name from this file, never user input.
    with sqlite3.connect(db_path) as connection:
        return connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


# ---------- SQL injection: catalog search ----------

# Every MovieRepository method that receives search text from the user.
REPOSITORY_SEARCHES = {
    "search_movies(title)": lambda repo, text: repo.search_movies(title=text),
    "search_movies(genre)": lambda repo, text: repo.search_movies(genre=text),
    "search_by_title": lambda repo, text: repo.search_by_title(text),
    "get_movies_by_genre": lambda repo, text: repo.get_movies_by_genre(text),
    "get_popular_movies_by_genres":
        lambda repo, text: repo.get_popular_movies_by_genres([text], min_ratings=0),
}

SERVICE_SEARCHES = {
    "CatalogService.search(title)": lambda service, text: service.search(title=text),
    "CatalogService.search(genre)": lambda service, text: service.search(genre=text),
}


@pytest.mark.parametrize("payload", SQL_PAYLOADS)
@pytest.mark.parametrize("search", REPOSITORY_SEARCHES.values(),
                         ids=REPOSITORY_SEARCHES.keys())
def test_repository_search_keeps_movies_table_intact(
        movie_repository, db_path, search, payload):
    # Arrange
    rows_before = movie_repository.count_movies()

    # Act: no exception should escape.
    search(movie_repository, payload)

    # Assert
    assert "movies" in table_names(db_path)
    assert movie_repository.count_movies() == rows_before


@pytest.mark.parametrize("payload", SQL_PAYLOADS)
@pytest.mark.parametrize("search", SERVICE_SEARCHES.values(),
                         ids=SERVICE_SEARCHES.keys())
def test_catalog_service_search_keeps_movies_table_intact(
        catalog, movie_repository, db_path, search, payload):
    rows_before = movie_repository.count_movies()

    search(catalog, payload)

    assert "movies" in table_names(db_path)
    assert movie_repository.count_movies() == rows_before


@pytest.mark.parametrize("payload", SQL_PAYLOADS)
def test_repository_title_search_returns_only_literal_matches(
        movie_repository, payload):
    expected = LITERAL_MATCHES[payload]

    assert titles(movie_repository.search_movies(title=payload)) == expected
    assert titles(movie_repository.search_by_title(payload)) == expected


@pytest.mark.parametrize("payload", SQL_PAYLOADS)
def test_catalog_service_title_search_returns_only_literal_matches(
        catalog, payload):
    assert titles(catalog.search(title=payload)) == LITERAL_MATCHES[payload]


@pytest.mark.parametrize("payload", SQL_PAYLOADS)
def test_genre_filter_payload_matches_no_genre(movie_repository, catalog, payload):
    # No genre is named like a payload, so an injected OR must not
    # turn the filter into "every movie".
    assert movie_repository.search_movies(genre=payload) == []
    assert movie_repository.get_movies_by_genre(payload) == []
    assert movie_repository.get_popular_movies_by_genres([payload], min_ratings=0) == []
    assert catalog.search(genre=payload) == []


# ---------- SQL injection: login ----------

@pytest.mark.parametrize(
    "username, password",
    [(OR_TRUE, OR_TRUE), ("alice", OR_TRUE)],
    ids=["payload-as-both", "payload-as-password"],
)
def test_login_injection_fails_with_generic_error(auth, db_path, username, password):
    # Arrange: a real account exists, so an "always true" query would log in as it.
    auth.register_user("alice", PASSWORD)
    users_before = count_rows(db_path, "users")

    # Act / Assert: the same ValueError as any wrong login, nothing else.
    with pytest.raises(ValueError) as error:
        auth.login_user(username, password)

    assert str(error.value) == "Invalid username or password."
    assert count_rows(db_path, "users") == users_before


def test_login_injection_on_empty_database_creates_no_user(auth, db_path):
    with pytest.raises(ValueError, match="^Invalid username or password.$"):
        auth.login_user(OR_TRUE, OR_TRUE)

    assert count_rows(db_path, "users") == 0
    assert "users" in table_names(db_path)


# ---------- NFR-04: no plaintext password in the logs ----------

def test_plaintext_password_never_logged(auth, caplog):
    # Capture every logger at every level while the auth flow runs:
    # register, a good login, and a failed login with a wrong password.
    caplog.set_level(logging.DEBUG)
    wrong_password = "Wr0ng-Pa55word!"

    auth.register_user("alice", PASSWORD)
    auth.login_user("alice", PASSWORD)
    with pytest.raises(ValueError):
        auth.login_user("alice", wrong_password)

    for record in caplog.records:
        logged = record.getMessage() + " " + str(record.args or "")
        assert PASSWORD not in logged
        assert wrong_password not in logged
    assert PASSWORD not in caplog.text
    assert wrong_password not in caplog.text
