
import bcrypt

from src.database.user_repository import UserRepository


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

        if len(password_bytes) > 72:
            return False

        return bcrypt.checkpw(
            password_bytes,
            password_hash.encode("utf-8"),
        )

    def _validate_password(self, password: str) -> None:
        """Validate password requirements for registration."""

        if not password:
            raise ValueError("Password cannot be empty.")

        if len(password) < 8:
            raise ValueError(
                "Password must be at least 8 characters long."
            )

        if len(password.encode("utf-8")) > 72:
            raise ValueError(
                "Password cannot exceed 72 bytes."
            )

    def register_user(self, username: str, password: str):
        username = username.strip()

        if not username:
            raise ValueError("Username cannot be empty.")

        self._validate_password(password)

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
