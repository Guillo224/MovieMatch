import sqlite3
from pathlib import Path


class UserRepository:
    def __init__(self, db_path="data/movies.db"):
        self.db_path = Path(db_path)

        # Make sure the directory for the database exists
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