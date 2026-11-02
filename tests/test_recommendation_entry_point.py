# Issue #17: RecommendationService.get_recommendations, the entry point
# the GUI calls. Unit tests: the repositories are mocks over the shared
# sample_movies catalog, so the real engine runs without any database.

from unittest.mock import Mock

import pytest

from src.models.rating import Rating
from src.models.recommendation import RecommendationResult
from src.models.user import User
from src.services.recommendation_service import RecommendationService

USER_ID = 1


def popular_from(movies):
    # Behaves like MovieRepository.get_popular_movies on a real database:
    # most rated first, threshold applied, and limit=-1 means no limit.
    def get_popular_movies(limit, min_ratings):
        eligible = sorted(
            (movie for movie in movies if movie.rating_count >= min_ratings),
            key=lambda movie: (-movie.rating_count, movie.title),
        )
        return eligible if limit < 0 else eligible[:limit]
    return get_popular_movies


def make_service(movies, ratings, onboarding_complete=True, user_exists=True):
    movie_repository = Mock()
    movie_repository.get_popular_movies.side_effect = popular_from(movies)

    rating_repository = Mock()
    rating_repository.get_user_ratings.return_value = [
        Rating(USER_ID, movie_id, value) for movie_id, value in ratings.items()
    ]

    user_repository = Mock()
    user_repository.get_user_by_id.return_value = (
        User(USER_ID, "tester", "hash", "", onboarding_complete=onboarding_complete)
        if user_exists else None
    )
    return RecommendationService(
        movie_repository, rating_repository, user_repository=user_repository
    )


# Halloween and The Shining loved, Grumpier Old Men disliked.
HORROR_FAN = {5: 5.0, 6: 4.5, 3: 1.0}


def ids(result):
    return {item.movie.movie_id for item in result.items}


@pytest.mark.parametrize("complete, personalized", [(False, False), (True, True)])
def test_onboarding_complete_decides_the_mode(sample_movies, complete, personalized):
    service = make_service(sample_movies, HORROR_FAN, onboarding_complete=complete)

    result = service.get_recommendations(USER_ID, n=3)

    assert isinstance(result, RecommendationResult)
    assert result.personalized is personalized
    assert len(result.items) == 3


def test_personalized_results_exclude_rated_movies(sample_movies):
    service = make_service(sample_movies, HORROR_FAN)

    result = service.get_recommendations(USER_ID, n=100)

    assert result.personalized
    assert ids(result).isdisjoint(HORROR_FAN)
    assert all(item.score is not None for item in result.items)


def test_popular_for_incomplete_onboarding_excludes_rated_movies(sample_movies):
    # Toy Story and Alien are the two most rated movies in sample_movies.
    ratings = {1: 4.0, 8: 3.5}
    service = make_service(sample_movies, ratings, onboarding_complete=False)

    result = service.get_recommendations(USER_ID, n=3)

    assert not result.personalized
    assert [item.movie.movie_id for item in result.items] == [4, 6, 7]
    assert all(item.score is None for item in result.items)


def test_incomplete_onboarding_does_not_build_the_matrix(sample_movies):
    service = make_service(sample_movies, HORROR_FAN, onboarding_complete=False)

    service.get_recommendations(USER_ID, n=3)

    assert service._matrix is None


def test_unusable_ratings_fall_back_to_popular_without_rated_movies(sample_movies):
    # Onboarding is complete, but every rated movie has no valid genre
    # (only IMAX, "(no genres listed)", none), so no profile can be built.
    # Two of them are still popular enough to appear in the Popular list.
    ratings = {11: 4.0, 12: 3.0, 13: 5.0}
    service = make_service(sample_movies, ratings)

    result = service.get_recommendations(USER_ID, n=100)

    assert not result.personalized
    assert result.items
    assert ids(result).isdisjoint(ratings)


def test_no_personalized_items_left_falls_back_to_popular(sample_movies):
    # Issue #20: the user rated every movie in the matrix (1-10), so no
    # personalized item is left. Popular still has the eligible movies that
    # are not in the matrix (no valid genre), most rated first.
    ratings = {movie_id: 4.0 for movie_id in range(1, 11)}
    service = make_service(sample_movies, ratings)

    result = service.get_recommendations(USER_ID, n=10)

    assert not result.personalized
    assert [item.movie.movie_id for item in result.items] == [13, 11, 12]


def test_everything_rated_returns_an_empty_popular_result(sample_movies):
    # Issue #20: nothing left in either mode. The GUI gets an empty list
    # marked as not personalized, never an error.
    ratings = {movie.movie_id: 4.0 for movie in sample_movies}
    service = make_service(sample_movies, ratings)

    result = service.get_recommendations(USER_ID, n=10)

    assert not result.personalized
    assert result.items == []


def test_broken_catalog_is_a_runtime_error(sample_movies):
    # No eligible movies at all: the matrix cannot be built.
    service = make_service([], HORROR_FAN)

    with pytest.raises(RuntimeError):
        service.get_recommendations(USER_ID)


def test_unknown_user_is_a_value_error(sample_movies):
    service = make_service(sample_movies, {}, user_exists=False)

    with pytest.raises(ValueError):
        service.get_recommendations(USER_ID)


def test_missing_user_repository_is_a_runtime_error():
    service = RecommendationService(Mock(), Mock())

    with pytest.raises(RuntimeError):
        service.get_recommendations(USER_ID)


@pytest.mark.parametrize("n", [0, -1])
def test_n_below_one_is_a_value_error(sample_movies, n):
    service = make_service(sample_movies, HORROR_FAN)

    with pytest.raises(ValueError):
        service.get_recommendations(USER_ID, n=n)
