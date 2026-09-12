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
                password_hash TEXT NOT NULL,
                password_salt TEXT NOT NULL
            )
        """)

    def create_user(self, username, password_hash, password_salt):
        try:
            with self._connect() as connection:
                cursor = connection.execute(
                    """
                    INSERT INTO users (username, password_hash, password_salt)
                    VALUES (?, ?, ?)
                    """,
                    (username, password_hash, password_salt),
                )

                return User(
                    user_id=cursor.lastrowid,
                    username=username,
                    password_hash=password_hash,
                    password_salt=password_salt,
                )

        except sqlite3.IntegrityError as error:
            raise ValueError("Username already exists.") from error

        except sqlite3.Error as error:
            raise RuntimeError("A database error occurred.") from error
    
    def get_user_by_username(self, username):
        with self._connect() as connection:
            cursor = connection.execute(
                """
                SELECT user_id, username, password_hash, password_salt
                FROM users
                WHERE username = ?
                """,
            (username,),
            )

            row = cursor.fetchone()
        
        if row is None:
            return None

        return User(
            user_id=row[0],
            username=row[1],
            password_hash=row[2],
            password_salt=row[3],
        )