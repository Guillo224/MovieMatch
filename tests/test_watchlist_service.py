# Tests for WatchlistService (issue #15). Each test uses a fresh
# temporary database.

import pytest

from src.database.movie_repository import MovieRepository
from src.database.user_repository import UserRepository
from src.database.watchlist_repository import WatchlistRepository
from src.models.movie import Movie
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