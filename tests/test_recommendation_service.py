# Issue #14: RecommendationService end to end, on a temporary database.
# Checks that the service loads only eligible movies through the existing
# repositories and returns Recommendation objects ready for the GUI.

import sqlite3
import time
from pathlib import Path

import pytest

from db.db_init import DEFAULT_DB_PATH, get_connection
from src.database.movie_repository import MovieRepository
from src.database.rating_repository import RatingRepository
from src.database.user_repository import UserRepository
from src.models.movie import Movie
from src.models.recommendation import Recommendation
from src.recommendation import MIN_RATINGS
from src.services.recommendation_service import RecommendationService

# A Horror movie below the 50-ratings threshold: never recommended.
UNPOPULAR_HORROR = Movie(14, "Basement Tapes", 2019, rating_count=12, genres=["Horror"])


@pytest.fixture
def db_path(tmp_path, sample_movies):
    # A fresh database for every test, so tests never touch data/movies.db.
    path = tmp_path / "test_movies.db"
    get_connection(str(path)).close()

    movie_repo = MovieRepository(path)
    for movie in sample_movies + [UNPOPULAR_HORROR]:
        movie_repo.save_movie(movie)
    return path


@pytest.fixture
def service(db_path):
    return RecommendationService(MovieRepository(db_path), RatingRepository(db_path))


@pytest.fixture
def horror_fan_id(db_path):
    user = UserRepository(db_path).create_user("horrorfan", "not-a-real-hash", "")
    ratings = RatingRepository(db_path)
    ratings.rate_movie(user.user_id, 5, 5.0)  # Halloween
    ratings.rate_movie(user.user_id, 6, 4.5)  # The Shining
    ratings.rate_movie(user.user_id, 3, 1.0)  # Grumpier Old Men
    return user.user_id


def test_recommend_for_user_uses_saved_ratings(service, horror_fan_id):
    results = service.recommend_for_user(horror_fan_id, n=2)

    assert all(isinstance(result, Recommendation) for result in results)
    assert [result.movie.title for result in results] == ["Alien", "Scream"]
    assert all("Horror" in result.movie.genres for result in results)
    assert results[0].score >= results[1].score


def test_rated_and_ineligible_movies_are_not_recommended(service, horror_fan_id):
    recommended = {result.movie.movie_id for result in service.recommend_for_user(horror_fan_id, n=100)}
    assert recommended.isdisjoint({5, 6, 3})        # already rated
    assert recommended.isdisjoint({11, 12, 13})     # no valid genres
    assert UNPOPULAR_HORROR.movie_id not in recommended  # below threshold


def test_only_eligible_movies_are_in_the_matrix(service):
    matrix = service.feature_matrix
    assert UNPOPULAR_HORROR.movie_id not in matrix.row_of
    assert service.min_ratings == MIN_RATINGS


def test_onboarding_picks_work_without_saved_ratings(service):
    # FR-08: recommendations from picks that are not in the ratings table.
    results = service.recommend_from_ratings({1: 5.0, 2: 4.5}, n=3)
    assert results
    assert {1, 2}.isdisjoint(result.movie.movie_id for result in results)
    assert all(result.movie.genres for result in results)


def test_user_without_ratings_gets_a_clear_error(service, db_path):
    user = UserRepository(db_path).create_user("newbie", "not-a-real-hash", "")
    with pytest.raises(ValueError):
        service.recommend_for_user(user.user_id)


def test_matrix_is_built_once(service):
    first = service.feature_matrix
    service.recommend_from_ratings({5: 5.0})
    assert service.feature_matrix is first


def test_empty_catalog_is_a_runtime_error(tmp_path):
    path = tmp_path / "empty.db"
    service = RecommendationService(MovieRepository(path), RatingRepository(path))
    with pytest.raises(RuntimeError):
        service.recommend_from_ratings({1: 5.0})


# ---------- get_recommendations (issue #17) ----------
# The GUI entry point on a real SQLite database: onboarding_complete is
# read from the users table, ratings from the ratings table.

@pytest.fixture
def gui_service(db_path):
    return RecommendationService(
        MovieRepository(db_path), RatingRepository(db_path),
        user_repository=UserRepository(db_path),
    )


def test_user_without_onboarding_gets_popular_from_the_database(gui_service, db_path):
    user = UserRepository(db_path).create_user("newbie", "not-a-real-hash", "")
    RatingRepository(db_path).rate_movie(user.user_id, 1, 4.0)  # Toy Story

    result = gui_service.get_recommendations(user.user_id, n=3)

    assert not result.personalized
    # Most rated eligible movies, without the one the user already rated.
    assert [item.movie.title for item in result.items] == ["Alien", "Heat", "The Shining"]


def test_user_with_onboarding_gets_personalized_from_the_database(
        gui_service, db_path, horror_fan_id):
    UserRepository(db_path).set_onboarding_complete(horror_fan_id)

    result = gui_service.get_recommendations(horror_fan_id, n=2)

    assert result.personalized
    assert [item.movie.title for item in result.items] == ["Alien", "Scream"]


# ---------- NFR-02 on the real ml-32m catalog ----------
# Runs on the real database when it's on this computer, skipped otherwise.

REAL_DB = Path(DEFAULT_DB_PATH)


def real_catalog_is_loaded():
    if not REAL_DB.exists():
        return False
    connection = sqlite3.connect(REAL_DB)
    try:
        return connection.execute("SELECT COUNT(*) FROM movies").fetchone()[0] > 0
    except sqlite3.Error:
        return False
    finally:
        connection.close()


@pytest.mark.skipif(not real_catalog_is_loaded(),
                    reason="data/movies.db is missing or has no movies on this computer")
def test_real_catalog_recommendations_are_fast():
    service = RecommendationService(MovieRepository(REAL_DB), RatingRepository(REAL_DB))
    matrix = service.feature_matrix  # one-time load, not timed
    picks = {int(movie_id): 5.0 for movie_id in matrix.movie_ids[:5]}

    start = time.perf_counter()
    results = service.recommend_from_ratings(picks, n=20)
    elapsed = time.perf_counter() - start

    assert len(results) == 20
    assert set(picks).isdisjoint(result.movie.movie_id for result in results)
    # Generous bound so slow machines don't fail; it usually takes a few ms.
    assert elapsed < 0.5
