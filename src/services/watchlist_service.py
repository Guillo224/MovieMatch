"""
watchlist_service.py - Watchlist actions for the GUI (FR-06, issue #15).

The GUI calls this instead of WatchlistRepository directly (GUI -> Logic -> Data).
Besides add and remove, it offers toggle(), so a single "Add / Remove from
watchlist" button only needs one call.
"""

from src.models.movie import Movie
from src.database.errors import DatabaseError
from src.services.errors import ServiceError


class WatchlistService:
    def __init__(self, watchlist_repository):
        self._watchlist = watchlist_repository

    def add(self, user_id: int, movie_id: int) -> bool:
        # False means it was already there; it's never added twice.
        try:
            return self._watchlist.add_to_watchlist(user_id, movie_id)
        except DatabaseError as error:
            raise ServiceError(str(error)) from error

    def remove(self, user_id: int, movie_id: int) -> bool:
        # False means it wasn't in the watchlist.
        try:
            return self._watchlist.remove_from_watchlist(user_id, movie_id)
        except DatabaseError as error:
            raise ServiceError(str(error)) from error

    def toggle(self, user_id: int, movie_id: int) -> bool:
        # Adds the movie if it's missing, removes it if it's there.
        # Returns True if the movie ends up in the watchlist.
        try:
            if self._watchlist.is_in_watchlist(user_id, movie_id):
                self._watchlist.remove_from_watchlist(user_id, movie_id)
                return False
            self._watchlist.add_to_watchlist(user_id, movie_id)
            return True
        except DatabaseError as error:
            raise ServiceError(str(error)) from error

    def is_in_watchlist(self, user_id: int, movie_id: int) -> bool:
        try:
            return self._watchlist.is_in_watchlist(user_id, movie_id)
        except DatabaseError as error:
            raise ServiceError(str(error)) from error

    def get_watchlist(self, user_id: int) -> list[Movie]:
        # Most recently added first, as full Movie objects.
        try:
            return self._watchlist.get_watchlist(user_id)
        except DatabaseError as error:
            raise ServiceError(str(error)) from error
