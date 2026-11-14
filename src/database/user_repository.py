"""
user_repository.py - User persistence operations (FR-01, issue #9). *Done by Pablo.*

The users table is defined only in db/schema.sql. This repository used to
create its own copy of the table, which could end up with different columns
depending on which code ran first, so that was removed.
"""

from pathlib import Path

from db.db_init import DEFAULT_DB_PATH
from src.database.connection import Database
from src.database.errors import DuplicateRecordError, RecordNotFoundError
from src.models.user import User

# Columns we read every time we load a user.
USER_COLUMNS = (
    "user_id, username, password_hash, password_salt, onboarding_complete, created_at"
)


def _row_to_user(row):
    # Turns a database row into a User object.
    return User(
        user_id=row["user_id"],
        username=row["username"],
        password_hash=row["password_hash"],
        password_salt=row["password_salt"],
        onboarding_complete=bool(row["onboarding_complete"]),  # stored as 0/1
        created_at=row["created_at"],
    )


class UserRepository:
    def __init__(self, db_path=DEFAULT_DB_PATH):
        self.db_path = Path(db_path)
        # Creates/upgrades the database once and handles every connection.
        self.database = Database(self.db_path)

    def create_user(self, username, password_hash, password_salt):
        try:
            with self.database.transaction() as connection:
                cursor = connection.execute(
                    """
                    INSERT INTO users (username, password_hash, password_salt)
                    VALUES (?, ?, ?)
                    """,
                    (username, password_hash, password_salt),
                )
                user_id = cursor.lastrowid
        except DuplicateRecordError as error:
            # Same message as before, so AuthService shows it unchanged.
            raise DuplicateRecordError("Username already exists.") from error

        # Read it back so the User includes created_at and onboarding_complete.
        return self.get_user_by_id(user_id)

    def get_user_by_id(self, user_id):
        with self.database.transaction() as connection:
            row = connection.execute(
                f"SELECT {USER_COLUMNS} FROM users WHERE user_id = ?",
                (user_id,),
            ).fetchone()

        if row is None:
            return None
        return _row_to_user(row)

    def get_user_by_username(self, username):
        # Added change for case-insensitive, for example if username is "Pablo" at login finds the account "pablo" (issue #30).
        with self.database.transaction() as connection:
            row = connection.execute(
                f"SELECT {USER_COLUMNS} FROM users WHERE username = ? COLLATE NOCASE",  # Added change for issue #30
                (username,),
            ).fetchone()

        if row is None:
            return None
        return _row_to_user(row)

    def set_onboarding_complete(self, user_id, complete=True):
        # Marks that the user finished the onboarding flow (FR-08).
        with self.database.transaction() as connection:
            cursor = connection.execute(
                "UPDATE users SET onboarding_complete = ? WHERE user_id = ?",
                (1 if complete else 0, user_id),
            )
            # rowcount is 0 when no user has that id.
            if cursor.rowcount == 0:
                raise RecordNotFoundError(f"User {user_id} does not exist.")

    def delete_user(self, user_id):
        # ON DELETE CASCADE in the schema also removes the user's
        # ratings and watchlist. Returns False if the user didn't exist.
        with self.database.transaction() as connection:
            cursor = connection.execute(
                "DELETE FROM users WHERE user_id = ?", (user_id,)
            )
            return cursor.rowcount > 0