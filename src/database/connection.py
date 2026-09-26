"""
connection.py - Connection handling for the persistence layer (issue #9).

Every repository opens the database through the Database class below,
so all of them get the same behavior: foreign keys on, commit when the
operation works, rollback when it fails, and the connection always closed.
"""

import sqlite3
from contextlib import contextmanager  # lets a function be used with "with"
from pathlib import Path

from db.db_init import DEFAULT_DB_PATH, get_connection
from src.database.errors import DatabaseConnectionError, translate_error


class Database:
    def __init__(self, db_path=DEFAULT_DB_PATH):
        self.db_path = Path(db_path)

        # Create or upgrade the database file once, when the repository
        # is created, instead of re-running the schema on every query.
        try:
            get_connection(self.db_path).close()
        except (sqlite3.Error, OSError) as error:
            raise DatabaseConnectionError(
                f"Could not initialize the database at {self.db_path}."
            ) from error

    def _open(self):
        try:
            connection = sqlite3.connect(self.db_path, timeout=5)
            # Lets us read columns by name, like row["username"].
            connection.row_factory = sqlite3.Row
            # SQLite turns this off on every new connection, so we turn it back on.
            connection.execute("PRAGMA foreign_keys = ON;")
        except sqlite3.Error as error:
            raise DatabaseConnectionError(
                f"Could not open the database at {self.db_path}."
            ) from error
        return connection

    @contextmanager  # makes transaction() work with "with db.transaction() as connection:"
    def transaction(self):
        """Run a block of database work as one transaction.

        Usage inside a repository:
            with self.database.transaction() as connection:
                connection.execute(...)
        """
        connection = self._open()  # runs when the "with" block starts
        try:
            yield connection  # hands the connection to the "with" block and waits for it to finish
            # Everything in the block worked, so save it.
            connection.commit()
        except sqlite3.Error as error:
            # A database error: undo the whole block and raise our own error.
            connection.rollback()
            raise translate_error(error) from error
        except BaseException:
            # Any other error: still undo, then let it continue as it was.
            connection.rollback()
            raise
        finally:
            # Unlike "with sqlite3.connect()", this really closes the file.
            connection.close()