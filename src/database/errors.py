# errors.py python script

"""
errors.py — Persistence-layer exceptions (issue #9).

Repositories never let a raw sqlite3 error reach the services or the GUI.
Every sqlite3.Error is translated into one of the exceptions below, so the
caller can react to *what went wrong* (duplicate, missing record, invalid
value, database unavailable) without knowing anything about SQLite.

Compatibility: DatabaseError is a RuntimeError, and the "bad input" errors
are also ValueErrors, so existing code such as AuthService, which already
catches ValueError / RuntimeError, keeps working unchanged.
"""

import sqlite3


# DatabaseError class for all database errors
# It extends RuntimeError because Authservice already catches that.

class DatabaseError(RuntimeError):
    """Base class for every persistence-layer error."""

# Class in case the user couldn't open the .db file (bad path, locked by OneDrive, etc.)

class DatabaseConnectionError(DatabaseError):
    """The database file could not be opened, created or reached."""

# Something that should be unique already exists, like a taken username.
# It's also a ValueError so AuthService keeps showing
# "Username already exists." without any changes.

class DuplicateRecordError(DatabaseError, ValueError):
    """A record with the same unique key already exists."""

# The user or movie we're pointing to doesn't exist.

class RecordNotFoundError(DatabaseError, LookupError):
    """The user or movie referenced by an operation does not exist."""

# The value breaks a rule from schema.sql, like a rating of 7
# when only 0.5 to 5.0 is allowed.

class InvalidDataError(DatabaseError, ValueError):
    """A value breaks a database rule (e.g. a rating outside 0.5-5.0)."""

def translate_error(error: sqlite3.Error) -> DatabaseError:
    """Map a sqlite3 error to the matching persistence-layer exception."""
    message = str(error)
    
    # IntegrityError means one of the schema rules was broken.

    if isinstance(error, sqlite3.IntegrityError):
        if "UNIQUE constraint failed" in message:
            return DuplicateRecordError("This record already exists.")
        if "FOREIGN KEY constraint failed" in message:
            return RecordNotFoundError("The referenced user or movie does not exist.")
        if "CHECK constraint failed" in message or "NOT NULL constraint failed" in message:
            return InvalidDataError("The data does not meet the database rules.")
    
    # Problems reaching the file itself.

    if isinstance(error, sqlite3.OperationalError) and (
        "unable to open" in message or "locked" in message
    ):
        return DatabaseConnectionError("The database is not available right now.")
    
    # Anything else, like a typo in a query.

    return DatabaseError("A database error occurred.")