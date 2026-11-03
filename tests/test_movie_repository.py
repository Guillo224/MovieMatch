# Implementation of the test_movie_repository.py file
# File that verifies if search_movies function does what the checklist says, 
# without the need of opening the app or verifying results by hand. 


# Issue #6: catalog search/filter queries (FR-03).


import sqlite3
from pathlib import Path

import pytest

from db.db_init import DEFAULT_DB_PATH, get_connection
from src.database.movie_repository import MovieRepository
from src.models.movie import Movie

# Small catalog shaped like MovieLens: titles that share words, movies
# with several genres, one with no genres, and a title with a % in it.
SAMPLE_MOVIES = [
    Movie(1, "Toy Story", 1995, rating_count=1000,
          genres=["Adventure", "Animation", "Children", "Comedy", "Fantasy"],
          cast_names=["Tom Hanks", "Tim Allen"]),
    Movie(2, "Jumanji", 1995, rating_count=500,
          genres=["Adventure", "Children", "Fantasy"]),
    Movie(3, "Grumpier Old Men", 1995, rating_count=200,
          genres=["Comedy", "Romance"]),
    Movie(4, "Toy Soldiers", 1991, rating_count=80,
          genres=["Action", "Drama"]),
    Movie(5, "100% Love", 2011, rating_count=10, genres=["Comedy"]),
    Movie(6, "Obscure Short Film", 2010, rating_count=3, genres=[]),
]

ALL_IDS = [1, 2, 3, 4, 5, 6]  # already in most-rated-first order


@pytest.fixture
def db_path(tmp_path):
    # A fresh database for every test, so tests never touch data/movies.db.
    # get_connection creates every table from schema.sql the first time,
    # so opening and closing a connection is enough to set it up.
    path = tmp_path / "test_movies.db"
    connection = get_connection(str(path))
    connection.close()
    return path


@pytest.fixture
def movie_repo(db_path):
    repository = MovieRepository(db_path)
    for movie in SAMPLE_MOVIES:
        repository.save_movie(movie)
    return repository


def ids(movies):
    return [movie.movie_id for movie in movies]


def snapshot(db_path):
    # Every row of the catalog tables, to compare before and after searching.
    connection = sqlite3.connect(db_path)
    try:
        return {
            table: connection.execute(f"SELECT * FROM {table} ORDER BY 1, 2").fetchall()
            for table in ("movies", "genres", "movie_genres")
        }
    finally:
        connection.close()


# ---------- item 1: retrieve catalog movies ----------

def test_no_filters_returns_catalog_most_rated_first(movie_repo):
    assert ids(movie_repo.search_movies()) == ALL_IDS


def test_pages_cover_catalog_without_overlap(movie_repo):
    page1 = movie_repo.search_movies(limit=2, offset=0)
    page2 = movie_repo.search_movies(limit=2, offset=2)
    page3 = movie_repo.search_movies(limit=2, offset=4)
    assert ids(page1) + ids(page2) + ids(page3) == ALL_IDS


def test_offset_past_the_end_returns_empty(movie_repo):
    assert movie_repo.search_movies(offset=100) == []


def test_invalid_paging_values_are_rejected(movie_repo):
    with pytest.raises(ValueError):
        movie_repo.search_movies(limit=0)
    with pytest.raises(ValueError):
        movie_repo.search_movies(offset=-1)


# ---------- item 2: title search ----------

def test_title_search_is_case_insensitive(movie_repo):
    assert ids(movie_repo.search_movies(title="TOY")) == [1, 4]


def test_blank_title_means_no_title_filter(movie_repo):
    assert ids(movie_repo.search_movies(title="   ")) == ALL_IDS


def test_title_wildcards_are_literal(movie_repo):
    assert ids(movie_repo.search_movies(title="%")) == [5]
    assert movie_repo.search_movies(title="_") == []


# ---------- item 3: genre filtering ----------

def test_genre_filter_is_case_insensitive(movie_repo):
    assert ids(movie_repo.search_movies(genre="comedy")) == [1, 3, 5]


# ---------- item 4: combined filters ----------

def test_title_and_genre_together(movie_repo):
    assert ids(movie_repo.search_movies(title="toy", genre="Comedy")) == [1]
    assert ids(movie_repo.search_movies(title="toy", genre="Drama")) == [4]


def test_genre_filter_with_paging(movie_repo):
    assert ids(movie_repo.search_movies(genre="Comedy", limit=2)) == [1, 3]
    assert ids(movie_repo.search_movies(genre="Comedy", limit=2, offset=2)) == [5]


# ---------- item 5: format usable by the GUI ----------

def test_results_are_movie_objects_ready_for_the_gui(movie_repo):
    results = movie_repo.search_movies(title="toy story")
    assert isinstance(results, list)

    movie = results[0]
    assert isinstance(movie, Movie)
    assert movie.title == "Toy Story"
    assert movie.release_year == 1995
    assert movie.genres == ["Adventure", "Animation", "Children", "Comedy", "Fantasy"]
    assert movie.cast_names == ["Tom Hanks", "Tim Allen"]


# ---------- item 6: zero results ----------

def test_searches_with_no_match_return_empty_list(movie_repo):
    assert movie_repo.search_movies(title="zzzz") == []
    assert movie_repo.search_movies(genre="Western") == []               # genre doesn't exist
    assert movie_repo.search_movies(title="toy", genre="Romance") == []  # each matches, together don't


# ---------- item 7: representative catalog data ----------
# The tests above use the sample catalog. This one runs on the real
# ml-32m database when it's on this computer, and is skipped otherwise.

REAL_DB = Path(DEFAULT_DB_PATH)


def real_catalog_is_loaded():
    # The file can exist but be empty (SQLite creates it on first connect),
    # so we also check that the ml-32m movies were actually loaded into it.
    if not REAL_DB.exists():
        return False
    connection = sqlite3.connect(REAL_DB)
    try:
        return connection.execute("SELECT COUNT(*) FROM movies").fetchone()[0] > 0
    except sqlite3.Error:
        return False  # no movies table yet
    finally:
        connection.close()

@pytest.mark.skipif(not real_catalog_is_loaded(),
                    reason="data/movies.db is missing or has no movies on this computer")

def test_real_catalog_search():
    repository = MovieRepository(REAL_DB)
    total_before = repository.count_movies()

    results = repository.search_movies(title="star wars", genre="Sci-Fi", limit=10)
    assert results
    for movie in results:
        assert "star wars" in movie.title.lower()
        assert "Sci-Fi" in movie.genres
    counts = [movie.rating_count for movie in results]
    assert counts == sorted(counts, reverse=True)

    assert len(repository.search_movies(limit=50)) == 50
    assert repository.search_movies(title="zzzzqqqq") == []
    assert repository.count_movies() == total_before


# ---------- item 8: queries never modify the catalog ----------

def test_searches_do_not_modify_catalog(movie_repo, db_path):
    before = snapshot(db_path)

    movie_repo.search_movies()
    movie_repo.search_movies(title="toy")
    movie_repo.search_movies(genre="Comedy")
    movie_repo.search_movies(title="toy", genre="Comedy", limit=1, offset=1)
    movie_repo.search_movies(title="%")
    movie_repo.search_movies(genre="Western")

    assert snapshot(db_path) == before

# ---------- item 9: FR-08 onboarding genre filtering ----------
# Issue #13: Verify that onboarding retrieves popular movies
# matching the user's selected favorite genres.


def test_onboarding_movies_match_selected_genres(movie_repo):
    # Movies can match ANY selected genre (OR logic).
    movies = movie_repo.get_popular_movies_by_genres(
        ["Adventure", "Comedy"]
    )

    assert ids(movies) == [1, 2, 3]


def test_onboarding_movies_have_no_duplicates(movie_repo):
    # Toy Story belongs to both Adventure and Comedy,
    # but should only appear once.
    movies = movie_repo.get_popular_movies_by_genres(
        ["Adventure", "Comedy"]
    )

    movie_ids = ids(movies)

    assert len(movie_ids) == len(set(movie_ids))


def test_onboarding_movies_require_selected_genres(movie_repo):
    # No selected genres means no onboarding movies.
    movies = movie_repo.get_popular_movies_by_genres([])

    assert movies == []


def test_onboarding_movies_are_sorted_by_popularity(movie_repo):
    movies = movie_repo.get_popular_movies_by_genres(
        ["Adventure", "Comedy", "Action"]
    )

    assert ids(movies) == [1, 2, 3, 4]

    counts = [movie.rating_count for movie in movies]

    assert counts == sorted(counts, reverse=True)


def test_onboarding_movies_respect_limit(movie_repo):
    movies = movie_repo.get_popular_movies_by_genres(
        ["Adventure", "Comedy"],
        limit=2,
    )

    assert ids(movies) == [1, 2]


def test_onboarding_movies_respect_minimum_ratings(movie_repo):
    # Movie 5 has only 10 ratings, so it should be excluded
    # by the default popularity threshold of 50.
    movies = movie_repo.get_popular_movies_by_genres(
        ["Comedy"]
    )

    assert ids(movies) == [1, 3]

    # Lowering the threshold should include movie 5.
    movies = movie_repo.get_popular_movies_by_genres(
        ["Comedy"],
        min_ratings=0,
    )

    assert ids(movies) == [1, 3, 5]


def test_onboarding_genre_filter_does_not_modify_catalog(
    movie_repo, db_path
):
    before = snapshot(db_path)

    movie_repo.get_popular_movies_by_genres(
        ["Adventure", "Comedy"]
    )

    assert snapshot(db_path) == before
