"""
db_init.py — MovieMatch persistence-layer bootstrap.

Issue #2: Design SQLite schema & persistence layer (NFR-03).

Provides a single entry point, get_connection(), that every other module
in the persistence layer should use to open the SQLite database. It
guarantees two things on every connection, which is what NFR-03 actually
depends on:

1. Foreign keys are enforced (SQLite has them OFF by default per
   connection, so this must be set every time, not just once).
2. The schema in schema.sql exists (CREATE TABLE IF NOT EXISTS, so this
   is safe to call on every application startup — it will not wipe
   existing user data on restart).

The database file lives at data/movies.db, relative to the working
directory the application is launched from (matching the path already
used by UserRepository in src/database/user_repository.py) — not next
to this file, so every module resolves to the same database.

Usage:
    from db.db_init import get_connection

    conn = get_connection()
    conn.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)", (...))
    conn.commit()
"""

import sqlite3
from pathlib import Path

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"
DEFAULT_DB_PATH = "data/movies.db"


def get_connection(db_path: str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Open a SQLite connection with FKs enforced and schema applied.

    Safe to call repeatedly (e.g. once per app launch): existing tables
    and rows are left untouched, satisfying NFR-03 (data persists
    correctly across restarts).
    """
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        conn.executescript(f.read())
    conn.commit()
    return conn


if __name__ == "__main__":
    # Manual check: `python db_init.py` (run from the project root, so
    # data/movies.db lands in the right place) creates/updates the
    # database and prints the resulting tables, so a teammate can
    # confirm the schema applied without opening the GUI.
    connection = get_connection()
    tables = connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name;"
    ).fetchall()
    print(f"Database ready at: {DEFAULT_DB_PATH}")
    print("Tables:", [t[0] for t in tables])
    connection.close()