"""
base_repository.py - Shared setup for the repositories (issue #9, refactored in #33).

Every repository keeps the path it was given and one Database for that
path, which creates or upgrades the database file once when the
repository is built.
"""

from pathlib import Path

from db.db_init import DEFAULT_DB_PATH
from src.database.connection import Database


class BaseRepository:
    def __init__(self, db_path=DEFAULT_DB_PATH):
        self.db_path = Path(db_path)
        self.database = Database(self.db_path)
