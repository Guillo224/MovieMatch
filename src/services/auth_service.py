import hashlib
import os

from src.database.user_repository import UserRepository


class AuthService:
    def __init__(self, user_repository: UserRepository):
        self.user_repository = user_repository

    def _hash_password(self, password: str, salt: bytes | None = None):
        if salt is None:
            salt = os.urandom(16)

        password_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            100_000,
        )

        return salt.hex(), password_hash.hex()
        
    def register_user(self, username: str, password: str):
        # checks 
        username = username.strip()

        if not username:
            raise ValueError("Username cannot be empty.")

        if not password:
            raise ValueError("Password cannot be empty.")

        if len(password) < 8:
            raise ValueError("Password must be at least 8 characters long.")

        password_hash, password_salt = self._hash_password(password)

        return self.user_repository.create_user(
            username,
            password_hash,
            password_salt,
        )

        
        existing_user = self.user_repository.get_user_by_username(username)

        if existing_user is not None:
            raise ValueError("Username already exists.")

        password_hash, password_salt = self._hash_password(password)

        return self.user_repository.create_user(
            username,
            password_hash,
            password_salt,
        )