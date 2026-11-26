"""
catalog_service.py - Business logic for the Catalog screen (FR-03, FR-07, FR-09, issue #12).

This class sits between the PyQt6 windows and MovieRepository, so the GUI
never touches SQL. Dependencies only go one way: ui -> services -> database.
"""

from src.database.errors import DatabaseError, RecordNotFoundError
from src.models.movie import Movie
from src.services.errors import MovieNotFoundError, ServiceError

# How many movies the Catalog shows per page.
PAGE_SIZE = 50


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
        try:
            return self._movies.search_movies(
                title=title,
                genre=genre or None,
                limit=page_size,
                offset=offset,
            )
        except DatabaseError as error:
            raise ServiceError(str(error)) from error

    def get_genres(self) -> list[str]:
        # Genre names for the filter box, in alphabetical order.
        try:
            return self._movies.get_all_genres()
        except DatabaseError as error:
            raise ServiceError(str(error)) from error

    def get_movie_details(self, movie_id: int) -> Movie:
        # The detail view always needs a real movie. If the id doesn't
        # exist we raise an error instead of handing back None, so the GUI
        # can show a message rather than crash later on movie.title.
        try:
            movie = self._movies.get_movie(movie_id)
        except RecordNotFoundError as error:
            raise MovieNotFoundError(str(error)) from error
        except DatabaseError as error:
            raise ServiceError(str(error)) from error
        if movie is None:
            raise MovieNotFoundError(f"Movie {movie_id} was not found.")
        return movie
