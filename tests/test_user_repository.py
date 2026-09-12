import sqlite3

from src.database.user_repository import UserRepository


def test_database_creation(tmp_path):
    database = tmp_path / "test_movies.db"

    UserRepository(database)

    assert database.exists()


def test_users_table_creation(tmp_path):
    database = tmp_path / "test_movies.db"

    UserRepository(database)

    with sqlite3.connect(database) as connection:
        cursor = connection.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type='table' AND name='users'"
        )

        table = cursor.fetchone()

    assert table is not None
    assert table[0] == "users"