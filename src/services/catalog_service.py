"""
catalog_service.py - Business logic for the Catalog screen (FR-03, FR-07, FR-09, issue #12).

This class sits between the PyQt6 windows and MovieRepository, so the GUI
never touches SQL. Dependencies only go one way: ui -> services -> database.
"""

from src.database.errors import RecordNotFoundError
from src.models.movie import Movie
from src.recommendation.feature_vectors import EXCLUDED_GENRES
from src.services.error_handling import translate_database_errors
from src.services.errors import MovieNotFoundError

# How many movies the Catalog shows per page.
PAGE_SIZE = 50


def visible_genres(genres) -> list[str]:
    """Return the genres the GUI shows, in their original order.

    "IMAX" and "(no genres listed)" are not real genres, so they are
    hidden everywhere the user sees genres (W-2).
    """
    return [genre for genre in genres if genre not in EXCLUDED_GENRES]


class CatalogService:
    def __init__(self, movie_repository):
        # The repository comes in from outside (dependency injection)
        # instead of being created here. That way the tests can pass one
        # that points to a small test database.
        self._movies = movie_repository

    def search(self, title: str = "", genre: str | None = None, page: int = 1,
               page_size: int | None = None) -> list[Movie]:
        # One call covers everything the Catalog needs: browse, search by
        # title, filter by genre, or both. Page 1 is the first page.
        # Without a page_size, PAGE_SIZE is used. It's read here instead of
        # in the signature so it always picks up the current value.

        if page_size is None:
            page_size = PAGE_SIZE

        if page < 1:
            raise ValueError("page must be 1 or higher.")

        if page_size < 1:
            raise ValueError("page_size must be 1 or higher.")

        offset = (page - 1) * page_size
        with translate_database_errors():
            return self._movies.search_movies(
                title=title,
                genre=genre or None,
                limit=page_size,
                offset=offset,
            )

    def get_genres(self) -> list[str]:
        # Genre names for the filter box and the onboarding genre
        # selection, in alphabetical order and without excluded genres.
        with translate_database_errors():
            return visible_genres(self._movies.get_all_genres())

    def get_movie_details(self, movie_id: int) -> Movie:
        # The detail view always needs a real movie. If the id doesn't
        # exist we raise an error instead of handing back None, so the GUI
        # can show a message rather than crash later on movie.title.
        with translate_database_errors(
            {RecordNotFoundError: MovieNotFoundError}
        ):
            movie = self._movies.get_movie(movie_id)
        if movie is None:
            raise MovieNotFoundError(f"Movie {movie_id} was not found.")
        return movie
