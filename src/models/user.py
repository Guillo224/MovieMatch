from dataclasses import dataclass


@dataclass
class User:
    user_id: int | None
    username: str
    password_hash: str
    password_salt: str
    
    # Added new changes (issue #9):
    # Match the users table in schema.sql.
    # They have defaults so older code that builds a user 
    # with only the first four fields keeps working
    
    onboarding_complete: bool = False
    created_at: str | None = None