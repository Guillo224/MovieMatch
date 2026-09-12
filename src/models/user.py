from dataclasses import dataclass


@dataclass
class User:
    user_id: int | None
    username: str
    password_hash: str