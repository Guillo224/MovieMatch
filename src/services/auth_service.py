
import bcrypt

from src.database.user_repository import UserRepository

# Password rules for new accounts (FR-01, issue #38). Login and account
# deletion only check MAX_PASSWORD_BYTES, so accounts created under the
# older rules can still sign in.
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_BYTES = 72  # bcrypt ignores everything after 72 bytes.
PASSWORD_SYMBOLS = "@!#$%&"
PASSWORD_DIGITS = "0123456789"


def _password_rule_failures(password: str, username: str) -> list[str]:
    """Return the rules the password breaks, in a fixed order.

    Each row is (rule met?, rule description). Upper- and lowercase
    letters include accented ones (str.isupper / str.islower); digits are
    only 0-9, and only PASSWORD_SYMBOLS count as symbols.
    """
    rules = (
        (len(password) >= MIN_PASSWORD_LENGTH,
         f"at least {MIN_PASSWORD_LENGTH} characters"),
        (len(password.encode("utf-8")) <= MAX_PASSWORD_BYTES,
         f"no more than {MAX_PASSWORD_BYTES} bytes (UTF-8)"),
        (any(char.isupper() for char in password),
         "at least one uppercase letter"),
        (any(char.islower() for char in password),
         "at least one lowercase letter"),
        (any(char in PASSWORD_DIGITS for char in password),
         "at least one digit (0-9)"),
        (any(char in PASSWORD_SYMBOLS for char in password),
         f"at least one symbol ({' '.join(PASSWORD_SYMBOLS)})"),
        (password.casefold() != username.casefold(),
         "different from the username"),
    )
    return [description for met, description in rules if not met]


class AuthService:
    def __init__(self, user_repository: UserRepository):
        self.user_repository = user_repository

    def _hash_password(self, password: str) -> str:
        password_hash = bcrypt.hashpw(
            password.encode("utf-8"),
            bcrypt.gensalt(rounds=12),
        )
        return password_hash.decode("utf-8")

    def _verify_password(self, password: str, password_hash: str) -> bool:
        """Verify a password without exceeding bcrypt's byte limit."""

        password_bytes = password.encode("utf-8")

        if len(password_bytes) > MAX_PASSWORD_BYTES:
            return False

        return bcrypt.checkpw(
            password_bytes,
            password_hash.encode("utf-8"),
        )

    def _validate_password(self, password: str, username: str) -> None:
        """Validate password requirements for registration.

        Raises one ValueError that lists every rule the password breaks.
        """

        if not password:
            raise ValueError("Password cannot be empty.")

        failures = _password_rule_failures(password, username)

        if failures:
            raise ValueError(
                "Password does not meet these requirements:\n"
                + "\n".join(f"- {rule}" for rule in failures)
            )

    def register_user(self, username: str, password: str):
        username = username.strip()

        if not username:
            raise ValueError("Username cannot be empty.")

        self._validate_password(password, username)

        existing_user = (
            self.user_repository.get_user_by_username(username)
        )

        if existing_user is not None:
            raise ValueError("Username already exists.")

        password_hash = self._hash_password(password)

        return self.user_repository.create_user(
            username,
            password_hash,
            "",  # bcrypt includes its salt in the hash
        )

    def login_user(self, username: str, password: str):
        try:
            username = username.strip()

            if not username or not password:
                raise ValueError("Username and password are required.")

            user = self.user_repository.get_user_by_username(username)

            if user is None:
                raise ValueError("Invalid username or password.")

            if not self._verify_password(password, user.password_hash):
                raise ValueError("Invalid username or password.")

            return user

        except ValueError:
            raise

        except Exception as error:
            raise RuntimeError("Unable to complete login.") from error

    def delete_account(self, user_id: int, password: str):
        try:
            user = self.user_repository.get_user_by_id(user_id)

            if user is None:
                raise ValueError("User account does not exist.")

            if not password:
                raise ValueError("Password is required.")

            if not self._verify_password(password, user.password_hash):
                raise ValueError("Incorrect password.")

            deleted = self.user_repository.delete_user(user_id)

            if not deleted:
                raise ValueError("Unable to delete account.")

            return True

        except ValueError:
            raise

        except Exception as error:
            raise RuntimeError("Unable to delete account.") from error
