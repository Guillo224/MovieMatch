# Tests for RatingService (issue #15): the half-star rule on top of
# RatingRepository. Each test uses a fresh temporary database.
from unittest.mock import Mock

import pytest

from src.database.errors import DatabaseError, InvalidDataError
from src.database.movie_repository import MovieRepository
from src.database.rating_repository import RatingRepository
from src.database.user_repository import UserRepository
from src.models.movie import Movie
from src.services.errors import InvalidRatingError, ServiceError
from src.services.rating_service import SUPPORTED_RATINGS, RatingService


@pytest.fixture
def db_path(tmp_path):
    path = tmp_path / "test_rating_service.db"
    movies = MovieRepository(path)
    movies.save_movie(Movie(1, "Toy Story", 1995, genres=["Animation"]))
    movies.save_movie(Movie(2, "Jumanji", 1995, genres=["Adventure"]))
    return path


@pytest.fixture
def service(db_path):
    return RatingService(RatingRepository(db_path))


@pytest.fixture
def user_id(db_path):
    return UserRepository(db_path).create_user("pablo", "hash", "salt").user_id


def test_supported_ratings_are_half_stars_from_half_to_five():
    assert SUPPORTED_RATINGS == (0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0)


@pytest.mark.parametrize("value", [0.5, 1, 2.5, 3.0, 4.5, 5])
def test_supported_ratings_are_saved(service, user_id, value):
    service.rate_movie(user_id, 1, value)
    assert service.get_rating(user_id, 1).rating == value


@pytest.mark.parametrize("value", [3.7, 4.25, 0.0, 5.5, -1, True])
def test_unsupported_ratings_are_rejected_and_not_saved(service, user_id, value):
    with pytest.raises(InvalidRatingError) as raised:
        service.rate_movie(user_id, 1, value)
    assert isinstance(raised.value, ValueError)
    assert str(raised.value) == "Ratings go from 0.5 to 5.0 in half-star steps (0.5, 1.0, 1.5, ...)."

    assert service.get_rating(user_id, 1) is None



@pytest.mark.parametrize(
    "service_method, repository_method, args",
    [
        ("rate_movie", "rate_movie", (1, 1, 3.0)),
        ("get_rating", "get_rating", (1, 1)),
        ("get_user_ratings", "get_user_ratings", (1,)),
        ("remove_rating", "delete_rating", (1, 1)),
    ],
)
def test_rating_repository_failures_are_translated(
    service_method,
    repository_method,
    args,
):
    repository = Mock(spec=RatingRepository)
    original_error = DatabaseError("rating storage failed")

    repository_call = getattr(repository, repository_method)
    repository_call.side_effect = original_error

    service = RatingService(repository)

    with pytest.raises(
        ServiceError,
        match="rating storage failed",
    ) as raised:
        getattr(service, service_method)(*args)

    repository_call.assert_called_once_with(*args)

    assert raised.value.__cause__ is original_error
    assert isinstance(raised.value, RuntimeError)
    assert not isinstance(raised.value, DatabaseError)


def test_repository_invalid_data_error_becomes_invalid_rating_error():
    repository = Mock(spec=RatingRepository)
    original_error = InvalidDataError(
        "The data does not meet the database rules."
    )

    repository.rate_movie.side_effect = original_error
    service = RatingService(repository)

    with pytest.raises(InvalidRatingError) as raised:
        service.rate_movie(1, 2, 3.5)

    repository.rate_movie.assert_called_once_with(1, 2, 3.5)

    assert str(raised.value) == str(original_error)
    assert raised.value.__cause__ is original_error
    assert isinstance(raised.value, ValueError)
    assert isinstance(raised.value, RuntimeError)
    assert isinstance(raised.value, ServiceError)
    assert not isinstance(raised.value, DatabaseError)


def test_rating_service_does_not_translate_programming_errors():
    repository = Mock(spec=RatingRepository)
    original_error = TypeError("Unexpected programming error")

    repository.rate_movie.side_effect = original_error
    service = RatingService(repository)

    with pytest.raises(TypeError) as raised:
        service.rate_movie(1, 2, 3.5)

    repository.rate_movie.assert_called_once_with(1, 2, 3.5)
    assert raised.value is original_error


def test_rating_again_replaces_the_old_value(service, user_id):
    service.rate_movie(user_id, 1, 2.0)
    service.rate_movie(user_id, 1, 4.5)

    assert service.get_rating(user_id, 1).rating == 4.5
    assert len(service.get_user_ratings(user_id)) == 1


def test_get_user_ratings_returns_what_was_saved(service, user_id):
    service.rate_movie(user_id, 1, 4.0)
    service.rate_movie(user_id, 2, 3.5)

    saved = {r.movie_id: r.rating for r in service.get_user_ratings(user_id)}
    assert saved == {1: 4.0, 2: 3.5}


def test_remove_rating(service, user_id):
    service.rate_movie(user_id, 1, 4.0)

    assert service.remove_rating(user_id, 1) is True
    assert service.get_rating(user_id, 1) is None
    assert service.remove_rating(user_id, 1) is False
