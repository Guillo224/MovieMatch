# Persistence tests for RatingRepository (issue #15, FR-04).
# Each test uses a fresh temporary database, never data/movies.db.

import pytest

from src.database.errors import InvalidDataError, RecordNotFoundError
from src.database.movie_repository import MovieRepository
from src.database.rating_repository import RatingRepository
from src.database.user_repository import UserRepository
from src.models.movie import Movie


@pytest.fixture
def db_path(tmp_path):
    path = tmp_path / "test_ratings.db"
    movies = MovieRepository(path)
    movies.save_movie(Movie(1, "Toy Story", 1995, genres=["Animation"]))
    movies.save_movie(Movie(2, "Jumanji", 1995, genres=["Adventure"]))
    return path


@pytest.fixture
def ratings(db_path):
    return RatingRepository(db_path)


@pytest.fixture
def user_id(db_path):
    return UserRepository(db_path).create_user("pablo", "hash", "salt").user_id


def test_rate_movie_saves_the_rating(ratings, user_id):
    saved = ratings.rate_movie(user_id, 1, 4.5)

    assert (saved.user_id, saved.movie_id, saved.rating) == (user_id, 1, 4.5)
    assert saved.rated_at is not None
    assert ratings.get_rating(user_id, 1).rating == 4.5


def test_rating_the_same_movie_again_replaces_the_old_value(ratings, user_id):
    ratings.rate_movie(user_id, 1, 3.0)
    ratings.rate_movie(user_id, 1, 4.5)

    assert ratings.get_rating(user_id, 1).rating == 4.5
    assert ratings.count_user_ratings(user_id) == 1


def test_get_rating_returns_none_for_an_unrated_movie(ratings, user_id):
    assert ratings.get_rating(user_id, 1) is None


def test_get_user_ratings_returns_every_rating_newest_first(ratings, user_id):
    ratings.rate_movie(user_id, 1, 4.0)
    ratings.rate_movie(user_id, 2, 2.5)

    assert [r.movie_id for r in ratings.get_user_ratings(user_id)] == [2, 1]


def test_ratings_belong_to_their_own_user(db_path, ratings, user_id):
    other_id = UserRepository(db_path).create_user("guillermo", "hash", "salt").user_id
    ratings.rate_movie(user_id, 1, 5.0)
    ratings.rate_movie(other_id, 1, 1.0)

    assert ratings.get_rating(user_id, 1).rating == 5.0
    assert ratings.get_rating(other_id, 1).rating == 1.0


@pytest.mark.parametrize("value", [0.0, 0.4, 5.5, -1.0])
def test_ratings_outside_the_scale_are_rejected(ratings, user_id, value):
    with pytest.raises(InvalidDataError):
        ratings.rate_movie(user_id, 1, value)

    assert ratings.get_rating(user_id, 1) is None


def test_rating_a_movie_that_does_not_exist_raises_record_not_found(ratings, user_id):
    with pytest.raises(RecordNotFoundError):
        ratings.rate_movie(user_id, 999, 4.0)


def test_delete_rating(ratings, user_id):
    ratings.rate_movie(user_id, 1, 4.0)

    assert ratings.delete_rating(user_id, 1) is True
    assert ratings.get_rating(user_id, 1) is None
    # Deleting again finds nothing to delete.
    assert ratings.delete_rating(user_id, 1) is False