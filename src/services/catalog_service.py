
#Done for issue #12: Integrate catalog/database layer with PyQt6

"""
catalog_service.py - Business logic for the Catalog screen (FR-03, FR-07, FR-09, issue #12).

This class sits between the PyQt6 windows and MovieRepository, so the GUI
never touches SQL. Dependencies only go one way: ui -> services -> database.
"""

from src.database.errors import RecordNotFoundError
from src.models.movie import Movie

# How many movies the Catalog shows per page.
PAGE_SIZE = 50


class CatalogService:
    def __init__(self, movie_repository):
        # The repository comes in from outside (dependency injection)
        # instead of being created here. That way the tests can pass one
        # that points to a small test database.
        self._movies = movie_repository

    def search(self, title: str = "", genre: str | None = None, page: int = 1) -> list[Movie]:
        # One call covers everything the Catalog needs: browse, search by
        # title, filter by genre, or both. Page 1 is the first page.
        if page < 1:
            raise ValueError("page must be 1 or higher.")

        offset = (page - 1) * PAGE_SIZE
        return self._movies.search_movies(
            title=title,
            genre=genre or None,
            limit=PAGE_SIZE,
            offset=offset,
        )

    def get_genres(self) -> list[str]:
        # Genre names for the filter box, in alphabetical order.
        return self._movies.get_all_genres()

    def get_movie_details(self, movie_id: int) -> Movie:
        # The detail view always needs a real movie. If the id doesn't
        # exist we raise an error instead of handing back None, so the GUI
        # can show a message rather than crash later on movie.title.
        movie = self._movies.get_movie(movie_id)
        if movie is None:
            raise RecordNotFoundError(f"Movie {movie_id} was not found.")
        return movie
    