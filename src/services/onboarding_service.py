"""Business logic for MovieMatch onboarding (FR-08)."""

# Onboarding steps a user can still have pending.
GENRES_STEP = "genres"
RATINGS_STEP = "ratings"


def pending_onboarding_step(
    onboarding_complete: bool,
    has_favorite_genres: bool,
) -> str | None:
    """Return the onboarding step the user still has to finish.

    | onboarding_complete | has_favorite_genres | step         |
    |---------------------|---------------------|--------------|
    | True                | any                 | None         |
    | False               | False               | GENRES_STEP  |
    | False               | True                | RATINGS_STEP |
    """
    if onboarding_complete:
        return None

    if has_favorite_genres:
        return RATINGS_STEP

    return GENRES_STEP


class OnboardingService:
    REQUIRED_RATINGS = 5
    # Movies offered on the rating step, so the user is likely to
    # recognize at least REQUIRED_RATINGS of them.
    SUGGESTED_MOVIES = 40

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