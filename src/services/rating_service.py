"""
rating_service.py - Business rules for user ratings (FR-04, issue #15).

The GUI calls this instead of RatingRepository directly (GUI -> Logic -> Data).
It adds the half-star rule on top of the repository, which only checks the
0.5-5.0 range. RecommendationService (#14) reads the saved ratings straight
from RatingRepository, so both services work on the same data.
"""

from src.database.errors import DatabaseError, InvalidDataError
from src.models.rating import Rating
from src.services.errors import InvalidRatingError, ServiceError

# The ratings a user can pick: 0.5, 1.0, 1.5 ... 5.0 (half stars).
# The team chose this finer scale over plain 1-5, and it still covers 1-5.
SUPPORTED_RATINGS = tuple(step / 2 for step in range(1, 11))


class RatingService:
    def __init__(self, rating_repository):
        # Passed in from outside (dependency injection), so tests can use
        # a repository that points to a temporary database.
        self._ratings = rating_repository

    def rate_movie(self, user_id: int, movie_id: int, rating: float) -> Rating:
        # Rating the same movie again replaces the old value.
        self._check_supported(rating)
        try:
            return self._ratings.rate_movie(user_id, movie_id, rating)
        except InvalidDataError as error:
            raise InvalidRatingError(str(error)) from error
        except DatabaseError as error:
            raise ServiceError(str(error)) from error

    def get_rating(self, user_id: int, movie_id: int) -> Rating | None:
        # None means the user hasn't rated this movie yet.
        try:
            return self._ratings.get_rating(user_id, movie_id)
        except DatabaseError as error:
            raise ServiceError(str(error)) from error

    def get_user_ratings(self, user_id: int) -> list[Rating]:
        try:
            return self._ratings.get_user_ratings(user_id)
        except DatabaseError as error:
            raise ServiceError(str(error)) from error

    def remove_rating(self, user_id: int, movie_id: int) -> bool:
        # Returns False if there was no rating to remove.
        try:
            return self._ratings.delete_rating(user_id, movie_id)
        except DatabaseError as error:
            raise ServiceError(str(error)) from error

    @staticmethod
    def _check_supported(rating):
        # bool is a kind of int in Python (True == 1), so it's rejected on
        # purpose; otherwise rate_movie(..., True) would save a 1.0.
        if isinstance(rating, bool) or rating not in SUPPORTED_RATINGS:
            raise InvalidRatingError(
                "Ratings go from 0.5 to 5.0 in half-star steps (0.5, 1.0, 1.5, ...)."
            )
