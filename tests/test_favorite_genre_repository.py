
import pytest

from src.database.favorite_genre_repository import FavoriteGenreRepository
from src.database.user_repository import UserRepository


@pytest.fixture
def repositories(tmp_path):
    db_path = tmp_path / "test_movies.db"

    users = UserRepository(db_path)
    favorites = FavoriteGenreRepository(db_path)

    user = users.create_user(
        "testuser",
        "test_hash",
        "test_salt",
    )

    return favorites, user.user_id


def test_new_user_has_no_favorite_genres(repositories):
    favorites, user_id = repositories

    assert favorites.get_user_favorite_genres(user_id) == []


def test_save_favorite_genres(repositories):
    favorites, user_id = repositories

    favorites.save_user_favorite_genres(
        user_id,
        ["Action", "Drama", "Sci-Fi"],
    )

    assert favorites.get_user_favorite_genres(user_id) == [
        "Action",
        "Drama",
        "Sci-Fi",
    ]


def test_update_favorite_genres(repositories):
    favorites, user_id = repositories

    favorites.save_user_favorite_genres(
        user_id, ["Action", "Drama"]
    )

    favorites.save_user_favorite_genres(
        user_id, ["Comedy", "Horror"]
    )

    assert favorites.get_user_favorite_genres(user_id) == [
        "Comedy",
        "Horror",
    ]


def test_duplicate_genres_are_removed(repositories):
    favorites, user_id = repositories

    favorites.save_user_favorite_genres(
        user_id,
        ["Action", "Action", " Drama "],
    )

    assert favorites.get_user_favorite_genres(user_id) == [
        "Action",
        "Drama",
    ]


def test_empty_selection_is_rejected(repositories):
    favorites, user_id = repositories

    with pytest.raises(ValueError):
        favorites.save_user_favorite_genres(user_id, [])


def test_favorites_persist_across_repository_instances(
    repositories, tmp_path
):
    favorites, user_id = repositories

    favorites.save_user_favorite_genres(
        user_id, ["Sci-Fi", "Thriller"]
    )

    # Simulate reopening the application database.
    reopened = FavoriteGenreRepository(favorites.db_path)

    assert reopened.get_user_favorite_genres(user_id) == [
        "Sci-Fi",
        "Thriller",
    ]
