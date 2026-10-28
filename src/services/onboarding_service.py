"""Business logic for MovieMatch onboarding (FR-08)."""


class OnboardingService:
    REQUIRED_RATINGS = 5

    def __init__(self, rating_service, rating_repository):
        self.rating_service = rating_service
        self.rating_repository = rating_repository

    def save_ratings(
        self,
        user_id: int,
        ratings: dict[int, float],
    ) -> int:
        """Save selected ratings and return total rated movies."""

        for movie_id, rating in ratings.items():
            self.rating_service.rate_movie(
                user_id,
                movie_id,
                rating,
            )

        return self.get_rating_count(user_id)

    def get_rating_count(self, user_id: int) -> int:
        """Count distinct movies rated by the user."""
        return self.rating_repository.count_user_ratings(user_id)

    def has_completed_ratings(self, user_id: int) -> bool:
        """Check whether the user has rated at least five movies."""
        return (
            self.get_rating_count(user_id)
            >= self.REQUIRED_RATINGS
        )
    def remove_rating(
        self,
        user_id: int,
        movie_id: int,
    ) -> int:
        """Remove a rating and return the updated rating count."""

        self.rating_service.remove_rating(
            user_id,
            movie_id,
        )

        return self.get_rating_count(user_id)