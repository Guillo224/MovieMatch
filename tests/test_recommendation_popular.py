# Issue #17: the Popular fallback of RecommendationService.
# Unit tests: the repositories are mocks, so no database is touched.

from unittest.mock import Mock

import pytest

from src.models.movie import Movie
from src.models.recommendation import Recommendation
from src.recommendation import MIN_RATINGS
from src.services.recommendation_service import RecommendationService

# Already sorted by rating_count DESC, the way the repository returns them.
POPULAR = [
    Movie(1, "Toy Story", 1995, rating_count=1000, genres=["Animation"]),
    Movie(8, "Alien", 1979, rating_count=950, genres=["Horror", "Sci-Fi"]),
    Movie(4, "Heat", 1995, rating_count=900, genres=["Action"]),
    Movie(6, "The Shining", 1980, rating_count=800, genres=["Horror"]),
    Movie(7, "Scream", 1996, rating_count=700, genres=["Horror"]),
]


@pytest.fixture
def movie_repository():
    repository = Mock()
    # Behaves like SQLite's LIMIT: never more rows than asked for.
    repository.get_popular_movies.side_effect = (
        lambda limit, min_ratings: POPULAR[:limit]
    )
    return repository


@pytest.fixture
def service(movie_repository):
    return RecommendationService(movie_repository, Mock())


def test_popular_keeps_the_repository_order(service):
    results = service.popular(n=3)

    assert [result.movie.title for result in results] == ["Toy Story", "Alien", "Heat"]


def test_popular_results_have_no_score(service):
    results = service.popular(n=3)

    assert all(isinstance(result, Recommendation) for result in results)
    assert all(result.score is None for result in results)


def test_popular_uses_the_eligibility_threshold(service, movie_repository):
    service.popular(n=3)

    movie_repository.get_popular_movies.assert_called_once_with(
        limit=3, min_ratings=MIN_RATINGS
    )


def test_popular_skips_excluded_movies_and_still_returns_n(service):
    results = service.popular(n=3, exclude_ids={1, 4})

    assert [result.movie.movie_id for result in results] == [8, 6, 7]


def test_popular_returns_fewer_when_the_catalog_runs_out(service):
    results = service.popular(n=10)

    assert len(results) == len(POPULAR)


def test_popular_does_not_build_the_feature_matrix(service):
    service.popular(n=3)

    assert service._matrix is None


@pytest.mark.parametrize("n", [0, -1])
def test_popular_rejects_n_below_one(service, n):
    with pytest.raises(ValueError):
        service.popular(n=n)
