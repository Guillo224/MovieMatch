# watchlist_repository python script

# This script handles the watchlist operations of Movielens

"""
watchlist_repository.py - Watchlist persistence operations (FR-06, issue #9).

No separate model here: the GUI wants full movie info for the list,
so get_watchlist() returns Movie objects using the same query as
MovieRepository.
"""

from pathlib import Path

from db.db_init import DEFAULT_DB_PATH
from src.database.connection import Database
from src.database.movie_repository import MOVIE_SELECT, row_to_movie


class WatchlistRepository:
    def __init__(self, db_path=DEFAULT_DB_PATH):
        self.db_path = Path(db_path)
        self.database = Database(self.db_path)

    def add_to_watchlist(self, user_id, movie_id):
        # Returns True if it was added, False if it was already there.
        # DO NOTHING skips the insert instead of failing on the duplicate.
        # A missing user or movie still raises RecordNotFoundError.
        with self.database.transaction() as connection:
            cursor = connection.execute(
                """
                INSERT INTO watchlist (user_id, movie_id) VALUES (?, ?)
                ON CONFLICT (user_id, movie_id) DO NOTHING
                """,
                (user_id, movie_id),
            )
            return cursor.rowcount > 0

    def remove_from_watchlist(self, user_id, movie_id):
        # Returns False if the movie wasn't in the watchlist.
        with self.database.transaction() as connection:
            cursor = connection.execute(
                "DELETE FROM watchlist WHERE user_id = ? AND movie_id = ?",
                (user_id, movie_id),
            )
            return cursor.rowcount > 0

    def is_in_watchlist(self, user_id, movie_id):
        # Lets the GUI decide whether to show "Add" or "Remove".
        with self.database.transaction() as connection:
            row = connection.execute(
                "SELECT 1 FROM watchlist WHERE user_id = ? AND movie_id = ?",
                (user_id, movie_id),
            ).fetchone()
        return row is not None

    def get_watchlist(self, user_id):
        # The user's movies, most recently added first.
        # rowid breaks ties when two were added in the same second.
        with self.database.transaction() as connection:
            rows = connection.execute(
                MOVIE_SELECT
                + """
                  JOIN watchlist w ON w.movie_id = m.movie_id
                 WHERE w.user_id = ?
                 ORDER BY w.added_at DESC, w.rowid DESC
                """,
                (user_id,),
            ).fetchall()
        return [row_to_movie(row) for row in rows]