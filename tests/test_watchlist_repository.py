# Persistence tests for WatchlistRepository (issue #15, FR-06).
# Each test uses a fresh temporary database, never data/movies.db.

import pytest

from src.database.errors import RecordNotFoundError
from src.database.movie_repository import MovieRepository
from src.database.user_repository import UserRepository
from src.database.watchlist_repository import WatchlistRepository
from src.models.movie import Movie


@pytest.fixture
def db_path(tmp_path):
    path = tmp_path / "test_watchlist.db"
    movies = MovieRepository(path)
    movies.save_movie(Movie(1, "Toy Story", 1995, genres=["Animation"]))
    movies.save_movie(Movie(2, "Jumanji", 1995, genres=["Adventure"]))
    return path


@pytest.fixture
def watchlist(db_path):
    return WatchlistRepository(db_path)


@pytest.fixture
def user_id(db_path):
    return UserRepository(db_path).create_user("pablo", "hash", "salt").user_id


def titles(movies):
    return [movie.title for movie in movies]


def test_add_to_watchlist_saves_the_movie(watchlist, user_id):
    assert watchlist.add_to_watchlist(user_id, 1) is True
    assert titles(watchlist.get_watchlist(user_id)) == ["Toy Story"]


def test_adding_the_same_movie_twice_does_not_duplicate_it(watchlist, user_id):
    watchlist.add_to_watchlist(user_id, 1)

    # The second add is ignored instead of failing or creating a duplicate.
    assert watchlist.add_to_watchlist(user_id, 1) is False
    assert titles(watchlist.get_watchlist(user_id)) == ["Toy Story"]


def test_get_watchlist_returns_most_recent_first(watchlist, user_id):
    watchlist.add_to_watchlist(user_id, 1)
    watchlist.add_to_watchlist(user_id, 2)

    assert titles(watchlist.get_watchlist(user_id)) == ["Jumanji", "Toy Story"]


def test_remove_from_watchlist(watchlist, user_id):
    watchlist.add_to_watchlist(user_id, 1)

    assert watchlist.remove_from_watchlist(user_id, 1) is True
    assert watchlist.get_watchlist(user_id) == []
    # Removing again finds nothing to remove.
    assert watchlist.remove_from_watchlist(user_id, 1) is False


def test_is_in_watchlist(watchlist, user_id):
    assert watchlist.is_in_watchlist(user_id, 1) is False
    watchlist.add_to_watchlist(user_id, 1)
    assert watchlist.is_in_watchlist(user_id, 1) is True


def test_each_user_has_their_own_watchlist(db_path, watchlist, user_id):
    other_id = UserRepository(db_path).create_user("guillermo", "hash", "salt").user_id
    watchlist.add_to_watchlist(user_id, 1)
    watchlist.add_to_watchlist(other_id, 2)

    assert titles(watchlist.get_watchlist(user_id)) == ["Toy Story"]
    assert titles(watchlist.get_watchlist(other_id)) == ["Jumanji"]


def test_watchlist_returns_full_movie_objects(watchlist, user_id):
    watchlist.add_to_watchlist(user_id, 1)
    movie = watchlist.get_watchlist(user_id)[0]

    assert (movie.movie_id, movie.release_year, movie.genres) == (1, 1995, ["Animation"])


def test_adding_a_movie_that_does_not_exist_raises_record_not_found(watchlist, user_id):
    with pytest.raises(RecordNotFoundError):
        watchlist.add_to_watchlist(user_id, 999)