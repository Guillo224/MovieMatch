import sqlite3
from pathlib import Path

from src.models.user import User


class UserRepository:
    def __init__(self, db_path="data/movies.db"):
        self.db_path = Path(db_path)

        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        self._create_users_table()

    def _connect(self):
        return sqlite3.connect(self.db_path)

    def _create_users_table(self):
        with self._connect() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL
                )
            """)

    def create_user(self, username, password_hash):
        with self._connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO users (username, password_hash)
                VALUES (?, ?)
                """,
                (username, password_hash),
            )

            return User(
                user_id=cursor.lastrowid,
                username=username,
                password_hash=password_hash,
            )