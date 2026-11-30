# Tests for WatchlistService (issue #15). Each test uses a fresh
# temporary database.
from unittest.mock import Mock

import pytest

from src.database.errors import DatabaseError
from src.database.movie_repository import MovieRepository
from src.database.user_repository import UserRepository
from src.database.watchlist_repository import WatchlistRepository
from src.models.movie import Movie
from src.services.errors import ServiceError
from src.services.watchlist_service import WatchlistService


@pytest.fixture
def db_path(tmp_path):
    path = tmp_path / "test_watchlist_service.db"
    movies = MovieRepository(path)
    movies.save_movie(Movie(1, "Toy Story", 1995, genres=["Animation"]))
    movies.save_movie(Movie(2, "Jumanji", 1995, genres=["Adventure"]))
    return path


@pytest.fixture
def service(db_path):
    return WatchlistService(WatchlistRepository(db_path))


@pytest.fixture
def user_id(db_path):
    return UserRepository(db_path).create_user("pablo", "hash", "salt").user_id


def titles(movies):
    return [movie.title for movie in movies]


def test_add_and_get_watchlist(service, user_id):
    assert service.add(user_id, 1) is True
    assert titles(service.get_watchlist(user_id)) == ["Toy Story"]


def test_adding_twice_does_not_duplicate(service, user_id):
    service.add(user_id, 1)

    assert service.add(user_id, 1) is False
    assert titles(service.get_watchlist(user_id)) == ["Toy Story"]


def test_remove(service, user_id):
    service.add(user_id, 1)

    assert service.remove(user_id, 1) is True
    assert service.get_watchlist(user_id) == []
    assert service.remove(user_id, 1) is False


def test_toggle_adds_then_removes(service, user_id):
    assert service.toggle(user_id, 1) is True
    assert service.is_in_watchlist(user_id, 1) is True

    assert service.toggle(user_id, 1) is False
    assert service.is_in_watchlist(user_id, 1) is False


@pytest.mark.parametrize(
    "operation, present",
    [
        ("is_in_watchlist", True),
        ("remove_from_watchlist", True),
        ("add_to_watchlist", False),
    ],
)
def test_toggle_translates_failures_from_each_repository_operation(
    operation,
    present,
):
    repository = Mock(spec=WatchlistRepository)
    repository.is_in_watchlist.return_value = present

    original_error = DatabaseError("watchlist storage failed")
    repository_call = getattr(repository, operation)
    repository_call.side_effect = original_error

    service = WatchlistService(repository)

    with pytest.raises(
        ServiceError,
        match="watchlist storage failed",
    ) as raised:
        service.toggle(1, 2)

    repository.is_in_watchlist.assert_called_once_with(1, 2)
    repository_call.assert_called_once_with(1, 2)

    if operation == "is_in_watchlist":
        repository.add_to_watchlist.assert_not_called()
        repository.remove_from_watchlist.assert_not_called()

    elif operation == "remove_from_watchlist":
        repository.add_to_watchlist.assert_not_called()

    elif operation == "add_to_watchlist":
        repository.remove_from_watchlist.assert_not_called()

    assert raised.value.__cause__ is original_error
    assert isinstance(raised.value, RuntimeError)
    assert not isinstance(raised.value, DatabaseError)


@pytest.mark.parametrize(
    "service_method, repository_method, args",
    [
        ("add", "add_to_watchlist", (1, 2)),
        ("remove", "remove_from_watchlist", (1, 2)),
        ("is_in_watchlist", "is_in_watchlist", (1, 2)),
        ("get_watchlist", "get_watchlist", (1,)),
    ],
)
def test_watchlist_repository_failures_are_translated(
    service_method,
    repository_method,
    args,
):
    repository = Mock(spec=WatchlistRepository)
    original_error = DatabaseError("watchlist storage failed")

    repository_call = getattr(repository, repository_method)
    repository_call.side_effect = original_error

    service = WatchlistService(repository)

    with pytest.raises(
        ServiceError,
        match="watchlist storage failed",
    ) as raised:
        getattr(service, service_method)(*args)

    repository_call.assert_called_once_with(*args)

    assert raised.value.__cause__ is original_error
    assert isinstance(raised.value, RuntimeError)
    assert not isinstance(raised.value, DatabaseError)


def test_watchlist_does_not_translate_programming_errors():
    repository = Mock(spec=WatchlistRepository)
    original_error = TypeError("Unexpected programming error")

    repository.add_to_watchlist.side_effect = original_error
    service = WatchlistService(repository)

    with pytest.raises(TypeError) as raised:
        service.add(1, 2)

    repository.add_to_watchlist.assert_called_once_with(1, 2)
    assert raised.value is original_error
