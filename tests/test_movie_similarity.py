# Issue #24: "More Like This" (FR-10) through RecommendationService,
# on a temporary database with the shared sample_movies catalog.

import pytest

from db.db_init import get_connection
from src.database.movie_repository import MovieRepository
from src.database.rating_repository import RatingRepository
from src.models.movie import Movie
from src.models.recommendation import Recommendation
from src.services.recommendation_service import RecommendationService

# Below the 50-ratings threshold, so it never enters the feature matrix.
UNPOPULAR_HORROR = Movie(14, "Basement Tapes", 2019, rating_count=12, genres=["Horror"])


@pytest.fixture
def service(tmp_path, sample_movies):
    # A fresh database for every test, so tests never touch data/movies.db.
    path = tmp_path / "test_movies.db"
    get_connection(str(path)).close()

    movie_repo = MovieRepository(path)
    for movie in sample_movies + [UNPOPULAR_HORROR]:
        movie_repo.save_movie(movie)
    return RecommendationService(MovieRepository(path), RatingRepository(path))


def ids(results):
    return [result.movie.movie_id for result in results]


def test_similar_movies_share_genres_best_first(service):
    # Halloween is pure Horror: The Shining matches exactly, then Alien
    # (Horror|Sci-Fi) and Scream (Horror|Mystery|Thriller).
    results = service.get_similar_movies(5, n=3)

    assert [result.movie.title for result in results] == ["The Shining", "Alien", "Scream"]
    assert results[0].score == pytest.approx(1.0)
    assert results[0].score > results[1].score > results[2].score


def test_selected_movie_is_not_in_its_own_results(service):
    for movie_id in (1, 3, 5, 9):
        assert movie_id not in ids(service.get_similar_movies(movie_id, n=20))


def test_movies_with_no_genre_in_common_are_left_out(service):
    # Toy Story only shares genres with Jumanji and the two Comedy|Romance
    # movies. Those two tie, and the more rated one (Notting Hill, 400)
    # comes before Grumpier Old Men (200).
    assert ids(service.get_similar_movies(1, n=20)) == [2, 9, 3]


@pytest.mark.parametrize("movie_id", [
    14,   # below the 50-ratings threshold
    11,   # only IMAX
    12,   # only "(no genres listed)"
    13,   # no genres at all
    999,  # not in the catalog
])
def test_unsupported_movies_return_an_empty_list(service, movie_id):
    assert service.get_similar_movies(movie_id) == []


def test_movie_with_no_similar_movies_returns_an_empty_list(service):
    # Planet Earth's only usable genre is Documentary, and no other movie has it.
    assert service.get_similar_movies(10) == []


def test_n_limits_the_results(service):
    assert ids(service.get_similar_movies(5, n=1)) == [6]


def test_invalid_n_is_rejected(service):
    with pytest.raises(ValueError):
        service.get_similar_movies(5, n=0)


@pytest.mark.parametrize("movie_id", [
    True,   # would otherwise be looked up as movie 1 (Toy Story)
    False,
    "5",
    5.0,
    None,
])
def test_non_integer_movie_id_is_rejected(service, movie_id):
    with pytest.raises(ValueError):
        service.get_similar_movies(movie_id)


def test_results_are_ready_for_the_gui(service):
    results = service.get_similar_movies(5, n=3)

    assert results
    for result in results:
        assert isinstance(result, Recommendation)
        assert isinstance(result.movie, Movie)
        assert result.movie.title
        assert 0.0 < result.score <= 1.0