import bcrypt
import pytest

from src.database.user_repository import UserRepository
from src.services.auth_service import PASSWORD_SYMBOLS, AuthService

# Meets every registration rule (issue #38).
VALID_PASSWORD = "Movie#Match1"


@pytest.fixture
def repository(tmp_path):
    return UserRepository(tmp_path / "test_movies.db")


@pytest.fixture
def auth_service(repository):
    return AuthService(repository)


def test_register_user(auth_service):
    user = auth_service.register_user(
        "testuser",
        VALID_PASSWORD,
    )

    assert user.user_id is not None
    assert user.username == "testuser"

    # Plaintext password must never be stored.
    assert user.password_hash != VALID_PASSWORD

    # bcrypt hashes should be stored in password_hash.
    assert user.password_hash.startswith("$2")

    # password_salt remains only for compatibility with the shared schema.
    assert user.password_salt == ""

def test_duplicate_username_is_rejected(auth_service):
    auth_service.register_user(
        "testuser",
        VALID_PASSWORD,
    )

    with pytest.raises(ValueError):
        auth_service.register_user(
            "testuser",
            "Another#Pass2",
        )

def test_empty_username_is_rejected(auth_service):
    with pytest.raises(ValueError):
        auth_service.register_user("", VALID_PASSWORD)

def test_empty_password_is_rejected(auth_service):
    with pytest.raises(ValueError, match="Password cannot be empty"):
        auth_service.register_user("testuser", "")

def test_short_password_is_rejected(auth_service):
    with pytest.raises(ValueError):
        auth_service.register_user("testuser", "short")

def test_login_success(auth_service):
    auth_service.register_user("testuser", VALID_PASSWORD)

    user = auth_service.login_user(
        "testuser",
        VALID_PASSWORD,
    )

    assert user.username == "testuser"

def test_login_wrong_password(auth_service):
    auth_service.register_user("testuser", VALID_PASSWORD)

    with pytest.raises(ValueError):
        auth_service.login_user(
            "testuser",
            "wrongpassword",
        )

def test_login_unknown_user(auth_service):
    with pytest.raises(ValueError):
        auth_service.login_user(
            "nobody",
            VALID_PASSWORD,
        )
def test_delete_account_success(auth_service, repository):
    user = auth_service.register_user(
        "deleteuser",
        VALID_PASSWORD,
    )

    auth_service.delete_account(
        user.user_id,
        VALID_PASSWORD,
    )

    deleted_user = repository.get_user_by_id(user.user_id)

    assert deleted_user is None

def test_delete_account_wrong_password(auth_service, repository):
    user = auth_service.register_user(
        "deleteuser",
        VALID_PASSWORD,
    )

    with pytest.raises(ValueError):
        auth_service.delete_account(
            user.user_id,
            "wrongpassword",
        )

    assert repository.get_user_by_id(user.user_id) is not None

def test_delete_account_unknown_user(auth_service):
    with pytest.raises(ValueError):
        auth_service.delete_account(
            99999,
            VALID_PASSWORD,
        )


def test_deleted_user_cannot_login(auth_service):
    user = auth_service.register_user(
        "deleteuser",
        VALID_PASSWORD,
    )

    auth_service.delete_account(
        user.user_id,
        VALID_PASSWORD,
    )

    with pytest.raises(ValueError):
        auth_service.login_user(
            "deleteuser",
            VALID_PASSWORD,
        )

# "Aa1@" covers the character-type rules, so only the length varies.
@pytest.fixture(params=[
    "Abcde1@x",                # exactly 8 characters
    "Aa1@" + "x" * 68,         # exactly 72 bytes
    "Aa1@" + "é" * 34,         # 72 bytes with 2-byte characters
    "Aa1@" + "😀" * 17,        # 72 bytes with 4-byte characters
])
def boundary_password(request):
    return request.param


def test_valid_password_boundaries(auth_service, boundary_password):
    user = auth_service.register_user("testuser", boundary_password)

    assert user.user_id is not None
    assert user.password_hash != boundary_password

    authenticated_user = auth_service.login_user(
        "testuser",
        boundary_password,
    )

    assert authenticated_user.user_id == user.user_id


@pytest.mark.parametrize("password", [
    "Aa1@" + "x" * 69,
    "Aa1@x" + "é" * 34,
    "Aa1@x" + "😀" * 17,
])

def test_oversized_password_is_rejected(auth_service, repository, password):
    with pytest.raises(ValueError, match="72 bytes"):
        auth_service.register_user("testuser", password)

    assert repository.get_user_by_username("testuser") is None


def test_minimum_password_length_boundary(auth_service):
    with pytest.raises(ValueError, match="at least 8 characters"):
        auth_service.register_user("testuser", "Abcd1@x")

def test_login_oversized_password_is_rejected(auth_service):
    password = "Aa1@" + "x" * 68

    auth_service.register_user("testuser", password)

    with pytest.raises(
        ValueError,
        match="Invalid username or password",
    ):
        auth_service.login_user("testuser", password + "b")


def test_delete_account_oversized_password_is_rejected(auth_service, repository):
    password = "Aa1@" + "x" * 68

    user = auth_service.register_user("testuser", password)

    with pytest.raises(ValueError, match="Incorrect password"):
        auth_service.delete_account(
            user.user_id,
            password + "b",
        )

    assert repository.get_user_by_id(user.user_id) is not None


# ---------- registration rules added in issue #38 ----------

def _rejection_message(auth_service, password, username="testuser"):
    with pytest.raises(ValueError) as error:
        auth_service.register_user(username, password)
    return str(error.value)


def test_missing_uppercase_is_rejected(auth_service):
    message = _rejection_message(auth_service, "movie#match1")

    assert "uppercase letter" in message
    assert "lowercase letter" not in message


def test_one_uppercase_letter_is_enough(auth_service):
    user = auth_service.register_user("testuser", "movie#matcH1")

    assert user.user_id is not None


def test_missing_lowercase_is_rejected(auth_service):
    message = _rejection_message(auth_service, "MOVIE#MATCH1")

    assert "lowercase letter" in message
    assert "uppercase letter" not in message


def test_one_lowercase_letter_is_enough(auth_service):
    user = auth_service.register_user("testuser", "MOVIE#MATCh1")

    assert user.user_id is not None


@pytest.mark.parametrize("password", ["Émile#movie1", "ÉMILé#MOVIE1"])
def test_accented_letters_count_as_upper_and_lowercase(auth_service, password):
    user = auth_service.register_user("testuser", password)

    assert user.user_id is not None


def test_missing_digit_is_rejected(auth_service):
    message = _rejection_message(auth_service, "Movie#Match")

    assert "digit (0-9)" in message


def test_one_digit_is_enough(auth_service):
    user = auth_service.register_user("testuser", "Movie#Match0")

    assert user.user_id is not None


def test_non_ascii_digit_does_not_count(auth_service):
    # "٣" is ARABIC-INDIC DIGIT THREE: str.isdigit() accepts it, the rule doesn't.
    message = _rejection_message(auth_service, "Movie#Match٣")

    assert "digit (0-9)" in message


def test_missing_symbol_is_rejected(auth_service):
    message = _rejection_message(auth_service, "MovieMatch12")

    assert "symbol (@ ! # $ % &)" in message


@pytest.mark.parametrize("symbol", list(PASSWORD_SYMBOLS))
def test_each_allowed_symbol_is_accepted(auth_service, symbol):
    user = auth_service.register_user("testuser", f"MovieMatch1{symbol}")

    assert user.user_id is not None


@pytest.mark.parametrize("character", ["-", "*", "?", "_", " ", "."])
def test_other_characters_do_not_count_as_symbol(auth_service, character):
    message = _rejection_message(auth_service, f"MovieMatch1{character}")

    assert "symbol" in message


def test_other_characters_are_allowed_with_a_valid_symbol(auth_service):
    user = auth_service.register_user("testuser", "Movie-Match 1&")

    assert user.user_id is not None


@pytest.mark.parametrize("password", ["Movie#Match1", "movie#MATCH1"])
def test_password_equal_to_username_is_rejected(auth_service, password):
    message = _rejection_message(auth_service, password, username="Movie#Match1")

    assert "different from the username" in message


def test_username_is_trimmed_before_comparing(auth_service):
    message = _rejection_message(
        auth_service, "Movie#Match1", username="  Movie#Match1  "
    )

    assert "different from the username" in message


def test_password_containing_the_username_is_accepted(auth_service):
    # Only a password equal to the username is rejected.
    user = auth_service.register_user("Guillo", "Guillo2245!")

    assert user.user_id is not None


def test_every_broken_rule_is_listed_in_one_message(auth_service):
    message = _rejection_message(auth_service, "abcdefgh")

    assert message.splitlines() == [
        "Password does not meet these requirements:",
        "- at least one uppercase letter",
        "- at least one digit (0-9)",
        "- at least one symbol (@ ! # $ % &)",
    ]


def test_rejected_password_creates_no_account(auth_service, repository):
    _rejection_message(auth_service, "abcdefgh")

    assert repository.get_user_by_username("testuser") is None


def test_existing_account_with_weak_password_can_still_log_in(
    auth_service, repository
):
    # Arrange: an account saved before issue #38, with a password that the
    # new rules would reject.
    weak_password = "password123"
    password_hash = bcrypt.hashpw(
        weak_password.encode("utf-8"), bcrypt.gensalt(rounds=4)
    ).decode("utf-8")
    old_user = repository.create_user("olduser", password_hash, "")

    # Act
    user = auth_service.login_user("olduser", weak_password)

    # Assert
    assert user.user_id == old_user.user_id


def test_existing_account_with_weak_password_can_be_deleted(
    auth_service, repository
):
    weak_password = "password123"
    password_hash = bcrypt.hashpw(
        weak_password.encode("utf-8"), bcrypt.gensalt(rounds=4)
    ).decode("utf-8")
    old_user = repository.create_user("olduser", password_hash, "")

    assert auth_service.delete_account(old_user.user_id, weak_password) is True
    assert repository.get_user_by_id(old_user.user_id) is None
