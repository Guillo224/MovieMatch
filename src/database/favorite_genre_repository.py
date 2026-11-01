
"""
favorite_genre_repository.py - User favorite genre persistence (FR-08).

Stores and retrieves genre preferences for individual users.
"""

from pathlib import Path

from db.db_init import DEFAULT_DB_PATH
from src.database.connection import Database


class FavoriteGenreRepository:
    def __init__(self, db_path=DEFAULT_DB_PATH):
        self.db_path = Path(db_path)
        self.database = Database(self.db_path)

    def get_user_favorite_genres(self, user_id: int) -> list[str]:
        """Retrieve a user's favorite genres."""
        with self.database.transaction() as connection:
            rows = connection.execute(
                """
                SELECT genre_name
                FROM user_favorite_genres
                WHERE user_id = ?
                ORDER BY genre_name
                """,
                (user_id,),
            ).fetchall()

        return [row["genre_name"] for row in rows]

    def save_user_favorite_genres(
        self, user_id: int, genres: list[str]
    ) -> None:
        """Replace a user's existing favorite genres."""

        # Remove duplicate selections and normalize whitespace.
        normalized_genres = sorted({
            genre.strip()
            for genre in genres
            if isinstance(genre, str) and genre.strip()
        })

        if not normalized_genres:
            raise ValueError(
                "At least one favorite genre must be selected."
            )

        with self.database.transaction() as connection:
            # Replace preferences in a single transaction.
            connection.execute(
                """
                DELETE FROM user_favorite_genres
                WHERE user_id = ?
                """,
                (user_id,),
            )

            connection.executemany(
                """
                INSERT INTO user_favorite_genres
                    (user_id, genre_name)
                VALUES (?, ?)
                """,
                [
                    (user_id, genre)
                    for genre in normalized_genres
                ],
            )
