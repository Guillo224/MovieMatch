from dataclasses import dataclass


@dataclass(frozen=True)
class Rating:
    user_id: int
    movie_id: int
    # The user's own rating, from 0.5 to 5.0.
    rating: float
    # When it was saved (set by the database).
    rated_at: str | None = None