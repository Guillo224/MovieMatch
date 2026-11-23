"""
test_recommendation_favorites.py - Issue #35: onboarding favorite genres
in the recommendation engine (FR-08).

Unit tests for the genre profile and the blend (pure NumPy, over the shared
sample_movies catalog), the decision table of get_recommendations with mock
repositories, and one end-to-end check on a temporary SQLite database.
"""

from unittest.mock import Mock

import numpy as np
import pytest

from db.db_init import get_connection
from src.database.favorite_genre_repository import FavoriteGenreRepository
from src.database.movie_repository import MovieRepository
from src.database.rating_repository import RatingRepository
from src.database.user_repository import UserRepository
from src.models.rating import Rating
from src.models.user import User
from src.recommendation import (
    EXCLUDED_GENRES,
    FAVORITE_GENRE_WEIGHT,
    blend_profiles,
    build_feature_matrix,
    build_genre_profile,
    build_user_profile,
    cosine_scores,
    usable_favorite_genres,
)
from src.services.recommendation_service import RecommendationService

USER_ID = 1
HORROR_IDS = {5, 6, 7, 8}
# Toy Story and Jumanji: family movies, no Horror at all.
FAMILY_FAN = {1: 5.0, 2: 4.5}


@pytest.fixture
def matrix(sample_movies):
    return build_feature_matrix(sample_movies)


def popular_from(movies):
    # Behaves like MovieRepository.get_popular_movies on a real database.
    def get_popular_movies(limit, min_ratings):
        eligible = sorted(
            (movie for movie in movies if movie.rating_count >= min_ratings),
            key=lambda movie: (-movie.rating_count, movie.title),
        )
        return eligible if limit < 0 else eligible[:limit]
    return get_popular_movies


def make_service(movies, ratings, favorites, onboarding_complete=True):
    movie_repository = Mock()
    movie_repository.get_popular_movies.side_effect = popular_from(movies)

    rating_repository = Mock()
    rating_repository.get_user_ratings.return_value = [
        Rating(USER_ID, movie_id, value) for movie_id, value in ratings.items()
    ]

    user_repository = Mock()
    user_repository.get_user_by_id.return_value = User(
        USER_ID, "tester", "hash", "", onboarding_complete=onboarding_complete
    )

    favorite_genre_repository = Mock()
    favorite_genre_repository.get_user_favorite_genres.return_value = favorites

    return RecommendationService(
        movie_repository,
        rating_repository,
        user_repository=user_repository,
        favorite_genre_repository=favorite_genre_repository,
    )


def ids(result):
    return {item.movie.movie_id for item in result.items}


def scores_by_id(result):
    return {item.movie.movie_id: item.score for item in result.items}


# ---------- pure engine: genre profile and blend ----------

def test_usable_favorite_genres_drops_excluded_genres():
    genres = ["Horror", "IMAX", "(no genres listed)"]

    assert usable_favorite_genres(genres) == {"Horror"}
    assert not usable_favorite_genres(EXCLUDED_GENRES)


def test_genre_profile_is_multi_hot_over_the_matrix_columns(matrix):
    profile = build_genre_profile(["Horror", "Comedy"], matrix)

    expected = [1.0 if genre in {"Horror", "Comedy"} else 0.0
                for genre in matrix.genres]
    assert profile.tolist() == expected


def test_genre_profile_ignores_excluded_and_unknown_genres(matrix):
    profile = build_genre_profile(["Horror", "IMAX", "Western"], matrix)

    assert profile.sum() == 1.0
    assert profile[matrix.genres.index("Horror")] == 1.0


@pytest.mark.parametrize("genres", [[], ["IMAX", "(no genres listed)"], ["Western"]])
def test_genre_profile_without_usable_genres_raises(matrix, genres):
    with pytest.raises(ValueError):
        build_genre_profile(genres, matrix)


def test_blend_scales_both_profiles_to_length_one_first():
    ratings = np.array([3.0, 0.0])
    genres = np.array([0.0, 0.5])

    blended = blend_profiles(ratings, genres, weight=0.3)

    assert blended == pytest.approx([0.7, 0.3])


@pytest.mark.parametrize("weight, expected", [(0.0, [1.0, 0.0]), (1.0, [0.0, 1.0])])
def test_blend_weight_limits_give_one_profile(weight, expected):
    blended = blend_profiles(np.array([2.0, 0.0]), np.array([0.0, 4.0]), weight)

    assert blended == pytest.approx(expected)


def test_blend_rejects_a_profile_with_no_genres():
    with pytest.raises(ValueError):
        blend_profiles(np.zeros(2), np.array([1.0, 0.0]))


@pytest.mark.parametrize("weight", [-0.1, 1.1])
def test_blend_rejects_weight_out_of_range(weight):
    with pytest.raises(ValueError):
        blend_profiles(np.array([1.0]), np.array([1.0]), weight)


def test_favorite_weight_keeps_ratings_as_the_main_signal():
    assert 0.0 < FAVORITE_GENRE_WEIGHT < 0.5


# ---------- service: decision table of get_recommendations ----------

def test_genre_only_profile_without_ratings(sample_movies):
    service = make_service(sample_movies, {}, ["Horror"], onboarding_complete=False)

    result = service.get_recommendations(USER_ID, n=2)

    assert result.personalized
    # The Shining and Halloween are Horror only (score 1.0); The Shining is
    # more rated, so it wins the tie.
    assert [item.movie.movie_id for item in result.items] == [6, 5]
    assert [item.score for item in result.items] == pytest.approx([1.0, 1.0])


def test_genre_only_profile_when_onboarding_is_incomplete_skips_rated_movies(
    sample_movies,
):
    # Onboarding not finished: the ratings don't build the profile yet,
    # but the movies already rated are still never recommended.
    ratings = {6: 5.0, 1: 2.0}
    service = make_service(sample_movies, ratings, ["Horror"], onboarding_complete=False)

    result = service.get_recommendations(USER_ID, n=100)

    assert result.personalized
    assert ids(result).isdisjoint(ratings)
    assert result.items[0].movie.movie_id == 5
    assert result.items[0].score == pytest.approx(1.0)


def test_ratings_only_profile_without_favorites(sample_movies):
    service = make_service(sample_movies, FAMILY_FAN, [])

    result = service.get_recommendations(USER_ID, n=100)

    expected = service.recommend_from_ratings(FAMILY_FAN, n=100)
    assert result.personalized
    assert result.items == expected
    assert all(scores_by_id(result)[movie_id] == 0.0 for movie_id in HORROR_IDS)


def test_blended_profile_mixes_ratings_and_favorites(sample_movies, matrix):
    service = make_service(sample_movies, FAMILY_FAN, ["Horror"])

    result = service.get_recommendations(USER_ID, n=100)

    expected_profile = blend_profiles(
        build_user_profile(FAMILY_FAN, matrix),
        build_genre_profile(["Horror"], matrix),
        FAVORITE_GENRE_WEIGHT,
    )
    expected = cosine_scores(expected_profile, matrix)
    scores = scores_by_id(result)
    assert result.personalized
    assert ids(result).isdisjoint(FAMILY_FAN)
    for movie_id, score in scores.items():
        assert score == pytest.approx(expected[matrix.row_of[movie_id]])
    # Horror got 0.0 from the ratings alone; the favorites lift it.
    assert all(scores[movie_id] > 0 for movie_id in HORROR_IDS)
    # Grumpier Old Men (Comedy|Romance) still matches the ratings, just
    # less than with the ratings alone.
    ratings_only = scores_by_id(make_service(sample_movies, FAMILY_FAN, [])
                                .get_recommendations(USER_ID, n=100))
    assert 0 < scores[3] < ratings_only[3]


def test_excluded_only_favorites_count_as_no_favorites(sample_movies):
    service = make_service(
        sample_movies, {}, ["IMAX", "(no genres listed)"], onboarding_complete=False
    )

    result = service.get_recommendations(USER_ID, n=3)

    assert not result.personalized
    assert all(item.score is None for item in result.items)
    # Same answer as no favorites at all: Popular without building the matrix.
    assert service._matrix is None


def test_excluded_favorites_do_not_change_the_ratings_profile(sample_movies):
    with_excluded = make_service(sample_movies, FAMILY_FAN, ["IMAX"])
    without = make_service(sample_movies, FAMILY_FAN, [])

    assert (with_excluded.get_recommendations(USER_ID, n=100).items
            == without.get_recommendations(USER_ID, n=100).items)


def test_favorites_outside_the_matrix_leave_the_ratings_profile(sample_movies):
    # "Western" is a real genre, but no eligible movie has it.
    with_western = make_service(sample_movies, FAMILY_FAN, ["Western"])
    without = make_service(sample_movies, FAMILY_FAN, [])

    result = with_western.get_recommendations(USER_ID, n=100)

    assert result.personalized
    assert result.items == without.get_recommendations(USER_ID, n=100).items


def test_no_favorites_and_no_ratings_fall_back_to_popular(sample_movies):
    service = make_service(sample_movies, {}, [])

    result = service.get_recommendations(USER_ID, n=3)

    assert not result.personalized
    # Toy Story, Alien and Heat are the three most rated movies.
    assert [item.movie.movie_id for item in result.items] == [1, 8, 4]
    assert service._matrix is None


def test_favorites_outside_the_matrix_fall_back_to_popular(sample_movies):
    # "Western" is a real genre, but no eligible movie has it.
    ratings = {11: 4.0}  # IMAX only: not in the matrix either
    service = make_service(sample_movies, ratings, ["Western"])

    result = service.get_recommendations(USER_ID, n=100)

    assert not result.personalized
    assert ids(result).isdisjoint(ratings)


def test_service_without_favorite_repository_keeps_the_old_behavior(sample_movies):
    service = make_service(sample_movies, {}, ["Horror"], onboarding_complete=False)
    service.favorite_genre_repository = None

    result = service.get_recommendations(USER_ID, n=3)

    assert not result.personalized


# ---------- end to end on a temporary database ----------

@pytest.fixture
def db_path(tmp_path, sample_movies):
    # A fresh database for every test, so tests never touch data/movies.db.
    path = tmp_path / "favorites_test.db"
    get_connection(str(path)).close()
    movie_repository = MovieRepository(path)
    for movie in sample_movies:
        movie_repository.save_movie(movie)
    return path


def test_saved_favorites_reach_the_recommendations(db_path):
    users = UserRepository(db_path)
    favorites = FavoriteGenreRepository(db_path)
    service = RecommendationService(
        MovieRepository(db_path),
        RatingRepository(db_path),
        user_repository=users,
        favorite_genre_repository=favorites,
    )
    user = users.create_user("newcomer", "hash", "salt")
    favorites.save_user_favorite_genres(user.user_id, ["Horror", "IMAX"])

    result = service.get_recommendations(user.user_id, n=4)

    assert result.personalized
    assert ids(result) == HORROR_IDS
