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

def test_create_user(tmp_path):
    database = tmp_path / "test_movies.db"
    repository = UserRepository(database)

    user = repository.create_user(
        "testuser",
        "fake_hash_for_testing",
        "fake_salt_for_testing",
    )

    assert user.user_id is not None
    assert user.username == "testuser"
    assert user.password_hash == "fake_hash_for_testing"
    assert user.password_salt == "fake_salt_for_testing"