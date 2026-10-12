from src.database.user_repository import UserRepository
from src.services.auth_service import AuthService
import pytest

def test_register_user(tmp_path):
    database = tmp_path / "test_movies.db"

    repository = UserRepository(database)
    auth_service = AuthService(repository)

    user = auth_service.register_user(
        "testuser",
        "password123",
    )

    assert user.user_id is not None
    assert user.username == "testuser"

    # Plaintext password must never be stored.
    assert user.password_hash != "password123"

    # bcrypt hashes should be stored in password_hash.
    assert user.password_hash.startswith("$2")

    # password_salt remains only for compatibility with the shared schema.
    assert user.password_salt == ""

def test_duplicate_username_is_rejected(tmp_path):
    database = tmp_path / "test_movies.db"

    repository = UserRepository(database)
    auth_service = AuthService(repository)

    auth_service.register_user(
        "testuser",
        "password123",
    )

    with pytest.raises(ValueError):
        auth_service.register_user(
            "testuser",
            "anotherpassword",
        )

def test_empty_username_is_rejected(tmp_path):
    repository = UserRepository(tmp_path / "test_movies.db")
    auth_service = AuthService(repository)

    with pytest.raises(ValueError):
        auth_service.register_user("", "password123")

def test_empty_password_is_rejected(tmp_path):
    repository = UserRepository(tmp_path / "test_movies.db")
    auth_service = AuthService(repository)

    with pytest.raises(ValueError):
        auth_service.register_user("testuser", "")

def test_short_password_is_rejected(tmp_path):
    repository = UserRepository(tmp_path / "test_movies.db")
    auth_service = AuthService(repository)

    with pytest.raises(ValueError):
        auth_service.register_user("testuser", "short")

def test_login_success(tmp_path):
    repository = UserRepository(tmp_path / "test_movies.db")
    auth_service = AuthService(repository)

    auth_service.register_user("testuser", "password123")

    user = auth_service.login_user(
        "testuser",
        "password123",
    )

    assert user.username == "testuser"

def test_login_wrong_password(tmp_path):
    repository = UserRepository(tmp_path / "test_movies.db")
    auth_service = AuthService(repository)

    auth_service.register_user("testuser", "password123")

    with pytest.raises(ValueError):
        auth_service.login_user(
            "testuser",
            "wrongpassword",
        )

def test_login_unknown_user(tmp_path):
    repository = UserRepository(tmp_path / "test_movies.db")
    auth_service = AuthService(repository)

    with pytest.raises(ValueError):
        auth_service.login_user(
            "nobody",
            "password123",
        )
def test_delete_account_success(tmp_path):
    repository = UserRepository(tmp_path / "test_movies.db")
    auth_service = AuthService(repository)

    user = auth_service.register_user(
        "deleteuser",
        "password123",
    )

    auth_service.delete_account(
        user.user_id,
        "password123",
    )

    deleted_user = repository.get_user_by_id(user.user_id)

    assert deleted_user is None

def test_delete_account_wrong_password(tmp_path):
    repository = UserRepository(tmp_path / "test_movies.db")
    auth_service = AuthService(repository)

    user = auth_service.register_user(
        "deleteuser",
        "password123",
    )

    with pytest.raises(ValueError):
        auth_service.delete_account(
            user.user_id,
            "wrongpassword",
        )

    assert repository.get_user_by_id(user.user_id) is not None

def test_delete_account_unknown_user(tmp_path):
    repository = UserRepository(tmp_path / "test_movies.db")
    auth_service = AuthService(repository)

    with pytest.raises(ValueError):
        auth_service.delete_account(
            99999,
            "password123",
        )


def test_deleted_user_cannot_login(tmp_path):
    repository = UserRepository(tmp_path / "test_movies.db")
    auth_service = AuthService(repository)

    user = auth_service.register_user(
        "deleteuser",
        "password123",
    )

    auth_service.delete_account(
        user.user_id,
        "password123",
    )

    with pytest.raises(ValueError):
        auth_service.login_user(
            "deleteuser",
            "password123",
        )
        