"""
test_repository_integrity.py - Issue #30, database integrity through the repositories.

test_db_integrity.py checks the schema rules with raw SQL. This file checks
what the rest of the app actually sees: that the repositories turn those
rules into our own errors (errors.py), that several user profiles never mix
their data, and that saving again updates instead of duplicating.

Tests marked xfail document known defects (see the defect list in the
issue). They are expected to fail until the defect is fixed; strict=True
makes pytest warn us when a fix lands so the marker can be removed.
"""

import pytest

from src.database.errors import (
    DuplicateRecordError,
    InvalidDataError,
    RecordNotFoundError,
)
from src.database.favorite_genre_repository import FavoriteGenreRepository
from src.database.movie_repository import MovieRepository
from src.database.rating_repository import RatingRepository
from src.database.user_repository import UserRepository
from src.database.watchlist_repository import WatchlistRepository
from src.models.movie import Movie


@pytest.fixture
def db_path(tmp_path):
    # Fresh database file for each test; the real data/movies.db is never touched.
    path = tmp_path / "repository_test.db"
    movies = MovieRepository(path)
    movies.save_movie(Movie(1, "Toy Story", 1995, genres=["Animation", "Comedy"]))
    movies.save_movie(Movie(2, "Jumanji", 1995, genres=["Adventure"]))
    movies.save_movie(Movie(3, "Heat", 1995, genres=["Action", "Crime"]))
    return path


@pytest.fixture
def repos(db_path):
    # One instance of each repository, all pointing to the same file.
    return {
        "users": UserRepository(db_path),
        "ratings": RatingRepository(db_path),
        "watchlist": WatchlistRepository(db_path),
        "genres": FavoriteGenreRepository(db_path),
    }


@pytest.fixture
def two_users(repos):
    pablo = repos["users"].create_user("pablo", "hash1", "salt1")
    guillermo = repos["users"].create_user("guillermo", "hash2", "salt2")
    return pablo, guillermo


# several user profiles

def test_each_user_only_sees_their_own_data(repos, two_users):
    pablo, guillermo = two_users

    repos["ratings"].rate_movie(pablo.user_id, 1, 4.5)
    repos["ratings"].rate_movie(guillermo.user_id, 1, 2.0)
    repos["ratings"].rate_movie(guillermo.user_id, 3, 5.0)
    repos["watchlist"].add_to_watchlist(pablo.user_id, 2)
    repos["genres"].save_user_favorite_genres(pablo.user_id, ["Comedy", "Animation"])
    repos["genres"].save_user_favorite_genres(guillermo.user_id, ["Action"])

    # Same movie, different rating per user.
    assert repos["ratings"].get_rating(pablo.user_id, 1).rating == 4.5
    assert repos["ratings"].get_rating(guillermo.user_id, 1).rating == 2.0

    assert repos["ratings"].count_user_ratings(pablo.user_id) == 1
    assert repos["ratings"].count_user_ratings(guillermo.user_id) == 2
    assert repos["ratings"].get_rating(pablo.user_id, 3) is None

    assert [m.title for m in repos["watchlist"].get_watchlist(pablo.user_id)] == ["Jumanji"]
    assert repos["watchlist"].get_watchlist(guillermo.user_id) == []

    assert repos["genres"].get_user_favorite_genres(pablo.user_id) == ["Animation", "Comedy"]
    assert repos["genres"].get_user_favorite_genres(guillermo.user_id) == ["Action"]


def test_updating_one_user_does_not_change_another(repos, two_users):
    pablo, guillermo = two_users
    repos["ratings"].rate_movie(pablo.user_id, 1, 4.5)
    repos["ratings"].rate_movie(guillermo.user_id, 1, 2.0)
    repos["genres"].save_user_favorite_genres(guillermo.user_id, ["Action"])

    repos["ratings"].rate_movie(pablo.user_id, 1, 1.0)
    repos["genres"].save_user_favorite_genres(pablo.user_id, ["Comedy"])
    repos["users"].set_onboarding_complete(pablo.user_id)

    assert repos["ratings"].get_rating(guillermo.user_id, 1).rating == 2.0
    assert repos["genres"].get_user_favorite_genres(guillermo.user_id) == ["Action"]
    assert repos["users"].get_user_by_id(guillermo.user_id).onboarding_complete is False


def test_deleting_a_user_keeps_the_other_users_data(repos, two_users):
    pablo, guillermo = two_users
    for user in two_users:
        repos["ratings"].rate_movie(user.user_id, 1, 3.0)
        repos["watchlist"].add_to_watchlist(user.user_id, 2)
        repos["genres"].save_user_favorite_genres(user.user_id, ["Comedy"])

    assert repos["users"].delete_user(pablo.user_id) is True

    assert repos["users"].get_user_by_id(pablo.user_id) is None
    assert repos["ratings"].count_user_ratings(pablo.user_id) == 0
    assert repos["watchlist"].get_watchlist(pablo.user_id) == []
    assert repos["genres"].get_user_favorite_genres(pablo.user_id) == []

    assert repos["ratings"].count_user_ratings(guillermo.user_id) == 1
    assert len(repos["watchlist"].get_watchlist(guillermo.user_id)) == 1
    assert repos["genres"].get_user_favorite_genres(guillermo.user_id) == ["Comedy"]


# saving again updates instead of duplicating

def test_rating_the_same_movie_again_replaces_the_rating(repos, two_users):
    pablo, _ = two_users
    repos["ratings"].rate_movie(pablo.user_id, 1, 2.0)
    repos["ratings"].rate_movie(pablo.user_id, 1, 4.5)

    assert repos["ratings"].count_user_ratings(pablo.user_id) == 1
    assert repos["ratings"].get_rating(pablo.user_id, 1).rating == 4.5


def test_adding_the_same_movie_to_the_watchlist_twice_keeps_one_entry(repos, two_users):
    pablo, _ = two_users
    repos["watchlist"].add_to_watchlist(pablo.user_id, 2)
    try:
        repos["watchlist"].add_to_watchlist(pablo.user_id, 2)
    except DuplicateRecordError:
        pass  # rejecting the duplicate is also acceptable

    assert [m.title for m in repos["watchlist"].get_watchlist(pablo.user_id)] == ["Jumanji"]


def test_saving_favorite_genres_replaces_and_removes_duplicates(repos, two_users):
    pablo, _ = two_users
    repos["genres"].save_user_favorite_genres(pablo.user_id, ["Comedy", "Drama"])
    repos["genres"].save_user_favorite_genres(pablo.user_id, ["Action", " Action ", "Horror"])

    assert repos["genres"].get_user_favorite_genres(pablo.user_id) == ["Action", "Horror"]


# schema rules come back as our own errors

def test_duplicate_username_raises_duplicate_record_error(repos, two_users):
    with pytest.raises(DuplicateRecordError, match="Username already exists."):
        repos["users"].create_user("pablo", "other_hash", "other_salt")


@pytest.mark.parametrize(
    "action",
    [
        lambda r: r["ratings"].rate_movie(99, 1, 4.0),
        lambda r: r["ratings"].rate_movie(1, 99, 4.0),
        lambda r: r["watchlist"].add_to_watchlist(99, 1),
        lambda r: r["watchlist"].add_to_watchlist(1, 99),
        lambda r: r["genres"].save_user_favorite_genres(99, ["Comedy"]),
        lambda r: r["users"].set_onboarding_complete(99),
    ],
    ids=[
        "rating_unknown_user",
        "rating_unknown_movie",
        "watchlist_unknown_user",
        "watchlist_unknown_movie",
        "favorite_genres_unknown_user",
        "onboarding_unknown_user",
    ],
)
def test_missing_user_or_movie_raises_record_not_found(repos, two_users, action):
    # two_users creates user_id 1, so only the 99s are missing.
    with pytest.raises(RecordNotFoundError):
        action(repos)


@pytest.mark.parametrize("rating", [0.0, 0.4, 5.5, 7.0])
def test_rating_outside_the_scale_raises_invalid_data(repos, two_users, rating):
    pablo, _ = two_users
    with pytest.raises(InvalidDataError):
        repos["ratings"].rate_movie(pablo.user_id, 1, rating)
    assert repos["ratings"].get_rating(pablo.user_id, 1) is None


def test_empty_favorite_genres_are_rejected_and_old_ones_kept(repos, two_users):
    pablo, _ = two_users
    repos["genres"].save_user_favorite_genres(pablo.user_id, ["Comedy"])

    with pytest.raises(ValueError):
        repos["genres"].save_user_favorite_genres(pablo.user_id, ["", "   "])

    assert repos["genres"].get_user_favorite_genres(pablo.user_id) == ["Comedy"]


# usernames ignore upper/lower case

@pytest.mark.parametrize("username", ["Pablo", "PABLO", "pAbLo"])
def test_usernames_differing_only_in_case_are_rejected(repos, two_users, username):
    with pytest.raises(DuplicateRecordError, match="Username already exists."):
        repos["users"].create_user(username, "other_hash", "other_salt")


@pytest.mark.parametrize("typed", ["pablo", "Pablo", "PABLO"])
def test_user_is_found_whatever_the_case_typed_at_login(repos, two_users, typed):
    pablo, _ = two_users
    found = repos["users"].get_user_by_username(typed)

    assert found is not None
    assert found.user_id == pablo.user_id
    assert found.username == "pablo"  # stored exactly as it was registered


# known defects (documented, not fixed yet)

@pytest.mark.xfail(
    strict=True,
    reason="Low priority: RatingRepository accepts non half-star values like 3.27; "
           "RatingService already blocks them, so users cannot reach this.",
)
def test_rating_must_be_a_half_star_step(repos, two_users):
    pablo, _ = two_users
    with pytest.raises(InvalidDataError):
        repos["ratings"].rate_movie(pablo.user_id, 1, 3.27)