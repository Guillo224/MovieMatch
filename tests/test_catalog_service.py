# Tests for CatalogService (issue #12).
# They check the logic the Catalog screen depends on without opening any
# window, so they also run in the GitLab CI where there is no screen.
from unittest.mock import Mock

import pytest

from db.db_init import get_connection
from src.database.errors import DatabaseError, RecordNotFoundError
from src.database.movie_repository import MovieRepository
from src.models.movie import Movie
from src.services import catalog_service
from src.services.catalog_service import CatalogService
from src.services.errors import MovieNotFoundError, ServiceError

# Small catalog with shared words in titles and several genres per movie.
SAMPLE_MOVIES = [
    Movie(1, "Toy Story", 1995, rating_count=1000,
          synopsis="A cowboy doll feels threatened by a new space toy.",
          genres=["Adventure", "Animation", "Children", "Comedy", "Fantasy"],
          cast_names=["Tom Hanks", "Tim Allen"]),
    Movie(2, "Jumanji", 1995, rating_count=500,
          genres=["Adventure", "Children", "Fantasy"]),
    Movie(3, "Grumpier Old Men", 1995, rating_count=200,
          genres=["Comedy", "Romance"]),
    Movie(4, "Toy Soldiers", 1991, rating_count=80,
          genres=["Action", "Drama"]),
]


@pytest.fixture
def service(tmp_path):
    # Fresh test database for every test, same setup as test_movie_repository.py.
    path = tmp_path / "test_movies.db"
    get_connection(str(path)).close()

    repository = MovieRepository(path)
    for movie in SAMPLE_MOVIES:
        repository.save_movie(movie)

    # The repository is handed to the service from outside (dependency injection).
    return CatalogService(repository)


def titles(movies):
    return [movie.title for movie in movies]


# ---------- search ----------

def test_search_without_filters_returns_whole_catalog_most_rated_first(service):
    assert titles(service.search()) == [
        "Toy Story", "Jumanji", "Grumpier Old Men", "Toy Soldiers"]


def test_search_by_title_ignores_case(service):
    assert titles(service.search(title="TOY")) == ["Toy Story", "Toy Soldiers"]


def test_search_by_genre(service):
    assert titles(service.search(genre="Comedy")) == ["Toy Story", "Grumpier Old Men"]


def test_search_combines_title_and_genre(service):
    assert titles(service.search(title="toy", genre="Animation")) == ["Toy Story"]


def test_empty_genre_means_no_genre_filter(service):
    # The genre box may send "" or None when nothing is picked.
    assert len(service.search(genre="")) == 4
    assert len(service.search(genre=None)) == 4


def test_search_with_no_matches_returns_empty_list(service):
    assert service.search(title="does not exist") == []


def test_pages_split_the_results(service, monkeypatch):
    # Shrink the page size so 4 movies fill 2 pages.
    monkeypatch.setattr(catalog_service, "PAGE_SIZE", 2)

    assert titles(service.search(page=1)) == ["Toy Story", "Jumanji"]
    assert titles(service.search(page=2)) == ["Grumpier Old Men", "Toy Soldiers"]
    assert service.search(page=3) == []


def test_page_below_one_is_rejected(service):
    with pytest.raises(ValueError):
        service.search(page=0)


# ---------- genres ----------

def test_get_genres_returns_every_genre_in_order(service):
    assert service.get_genres() == [
        "Action", "Adventure", "Animation", "Children",
        "Comedy", "Drama", "Fantasy", "Romance"]


# ---------- movie details ----------

def test_results_are_complete_movie_objects(service):
    # The GUI gets Movie objects, never raw database rows.
    for movie in service.search():
        assert isinstance(movie, Movie)
        assert isinstance(movie.genres, list)
        assert isinstance(movie.cast_names, list)


def test_get_movie_details_returns_all_fields(service):
    movie = service.get_movie_details(1)

    assert movie.title == "Toy Story"
    assert movie.release_year == 1995
    assert movie.synopsis.startswith("A cowboy doll")
    assert movie.genres == ["Adventure", "Animation", "Children", "Comedy", "Fantasy"]
    assert movie.cast_names == ["Tom Hanks", "Tim Allen"]



def test_get_movie_details_unknown_id_raises_movie_not_found(service):
    with pytest.raises(
        MovieNotFoundError,
        match=r"Movie 999 was not found\.",
    ) as raised:
        service.get_movie_details(999)

    assert isinstance(raised.value, LookupError)
    assert isinstance(raised.value, ServiceError)


def test_catalog_missing_record_error_is_translated_and_chained():
    repository = Mock(spec=MovieRepository)
    original_error = RecordNotFoundError("Movie lookup failed.")
    repository.get_movie.side_effect = original_error

    service = CatalogService(repository)

    with pytest.raises(
        MovieNotFoundError,
        match="Movie lookup failed.",
    ) as raised:
        service.get_movie_details(9)

    repository.get_movie.assert_called_once_with(9)
    assert raised.value.__cause__ is original_error
    assert isinstance(raised.value, LookupError)
    assert isinstance(raised.value, ServiceError)


@pytest.mark.parametrize(
    "service_method, repository_method, args, expected_args, expected_kwargs",
    [
        (
            "search",
            "search_movies",
            (),
            (),
            {
                "title": "",
                "genre": None,
                "limit": catalog_service.PAGE_SIZE,
                "offset": 0,
            },
        ),
        (
            "get_genres",
            "get_all_genres",
            (),
            (),
            {},
        ),
        (
            "get_movie_details",
            "get_movie",
            (5,),
            (5,),
            {},
        ),
    ],
)
def test_catalog_repository_failures_are_translated(
    service_method,
    repository_method,
    args,
    expected_args,
    expected_kwargs,
):
    repository = Mock(spec=MovieRepository)
    original_error = DatabaseError("database failed")

    repository_call = getattr(repository, repository_method)
    repository_call.side_effect = original_error

    service = CatalogService(repository)

    with pytest.raises(ServiceError, match="database failed") as raised:
        getattr(service, service_method)(*args)

    repository_call.assert_called_once_with(
        *expected_args,
        **expected_kwargs,
    )

    assert raised.value.__cause__ is original_error
    assert isinstance(raised.value, RuntimeError)
    assert not isinstance(raised.value, DatabaseError)


def test_catalog_does_not_translate_programming_errors():
    repository = Mock(spec=MovieRepository)
    original_error = TypeError("Unexpected programming error")
    repository.get_movie.side_effect = original_error

    service = CatalogService(repository)

    with pytest.raises(TypeError) as raised:
        service.get_movie_details(5)

    repository.get_movie.assert_called_once_with(5)
    assert raised.value is original_error


# ---------- excluded genres (issue #39, W-2) ----------

def test_get_genres_hides_excluded_genres(tmp_path):
    # Arrange
    path = tmp_path / "test_movies.db"
    get_connection(str(path)).close()
    repository = MovieRepository(path)
    repository.save_movie(Movie(1, "The Dark Knight", 2008,
                                genres=["Action", "Crime", "IMAX"]))
    repository.save_movie(Movie(2, "Unknown Film", 2001,
                                genres=["(no genres listed)"]))

    # Act
    genres = CatalogService(repository).get_genres()

    # Assert
    assert genres == ["Action", "Crime"]


def test_visible_genres_keeps_order_and_drops_only_excluded():
    genres = ["Drama", "IMAX", "Action", "(no genres listed)"]

    assert catalog_service.visible_genres(genres) == ["Drama", "Action"]
