"""
rating_repository.py - Rating persistence operations (FR-04, issue #9).

These are the user's own ratings, which feed the recommendation engine.
They're separate from movies.avg_rating, the MovieLens community average,
which is only used for display and onboarding.
"""

from pathlib import Path

from db.db_init import DEFAULT_DB_PATH
from src.database.connection import Database
from src.database.errors import InvalidDataError
from src.models.rating import Rating

# Same limits as the CHECK in schema.sql.
MIN_RATING = 0.5
MAX_RATING = 5.0


def _row_to_rating(row):
    return Rating(
        user_id=row["user_id"],
        movie_id=row["movie_id"],
        rating=row["rating"],
        rated_at=row["rated_at"],
    )


class RatingRepository:
    def __init__(self, db_path=DEFAULT_DB_PATH):
        self.db_path = Path(db_path)
        self.database = Database(self.db_path)

    def rate_movie(self, user_id, movie_id, rating):
        # Rating the same movie again replaces the old value.
        # We check the range here too, so the user gets a clear message
        # instead of the generic one from the database CHECK.
        if not MIN_RATING <= rating <= MAX_RATING:
            raise InvalidDataError(
                f"Rating must be between {MIN_RATING} and {MAX_RATING}."
            )

        # If the user or movie doesn't exist, the foreign keys make this
        # fail and Database turns it into RecordNotFoundError.
        with self.database.transaction() as connection:
            connection.execute(
                """
                INSERT INTO ratings (user_id, movie_id, rating)
                VALUES (?, ?, ?)
                ON CONFLICT (user_id, movie_id) DO UPDATE SET
                    rating   = excluded.rating,
                    rated_at = datetime('now')
                """,
                (user_id, movie_id, rating),
            )

        return self.get_rating(user_id, movie_id)

    def get_rating(self, user_id, movie_id):
        with self.database.transaction() as connection:
            row = connection.execute(
                """
                SELECT user_id, movie_id, rating, rated_at
                  FROM ratings
                 WHERE user_id = ? AND movie_id = ?
                """,
                (user_id, movie_id),
            ).fetchone()

        if row is None:
            return None
        return _row_to_rating(row)

    def get_user_ratings(self, user_id):
        # All of the user's ratings, newest first. This is what the
        # recommendation engine will read.
        # rowid breaks ties when two ratings have the same timestamp.
        with self.database.transaction() as connection:
            rows = connection.execute(
                """
                SELECT user_id, movie_id, rating, rated_at
                  FROM ratings
                 WHERE user_id = ?
                 ORDER BY rated_at DESC, rowid DESC
                """,
                (user_id,),
            ).fetchall()
        return [_row_to_rating(row) for row in rows]

    def count_user_ratings(self, user_id):
        with self.database.transaction() as connection:
            return connection.execute(
                "SELECT COUNT(*) FROM ratings WHERE user_id = ?", (user_id,)
            ).fetchone()[0]

    def delete_rating(self, user_id, movie_id):
        # Returns False if there was nothing to delete.
        with self.database.transaction() as connection:
            cursor = connection.execute(
                "DELETE FROM ratings WHERE user_id = ? AND movie_id = ?",
                (user_id, movie_id),
            )
            return cursor.rowcount > 0