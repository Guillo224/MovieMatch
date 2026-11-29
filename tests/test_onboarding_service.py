from src.database.user_repository import UserRepository
from src.database.movie_repository import MovieRepository
from src.database.rating_repository import RatingRepository
from src.services.rating_service import RatingService
import pytest

from src.services.onboarding_service import (
    GENRES_STEP,
    RATINGS_STEP,
    OnboardingService,
    pending_onboarding_step,
)


def create_test_services(tmp_path):
    db_path = tmp_path / "test_onboarding.db"

    users = UserRepository(db_path=db_path)
    movies = MovieRepository(db_path=db_path)
    ratings = RatingRepository(db_path=db_path)

    rating_service = RatingService(ratings)
    onboarding_service = OnboardingService(
        rating_service,
        ratings,
    )

    user = users.create_user(
        "testuser",
        "test_hash",
        "",
    )

    # Create five movies in the temporary database.
    with movies.database.transaction() as connection:
        for movie_id in range(1, 6):
            connection.execute(
                """
                INSERT INTO movies (movie_id, title)
                VALUES (?, ?)
                """,
                (movie_id, f"Test Movie {movie_id}"),
            )

    return onboarding_service, user.user_id


def test_initial_rating_count(tmp_path):
    onboarding, user_id = create_test_services(tmp_path)

    assert onboarding.get_rating_count(user_id) == 0
    assert not onboarding.has_completed_ratings(user_id)


def test_saving_ratings(tmp_path):
    onboarding, user_id = create_test_services(tmp_path)

    count = onboarding.save_ratings(
        user_id,
        {
            1: 4.5,
            2: 3.0,
            3: 5.0,
        },
    )

    assert count == 3
    assert not onboarding.has_completed_ratings(user_id)


def test_five_ratings_complete_requirement(tmp_path):
    onboarding, user_id = create_test_services(tmp_path)

    count = onboarding.save_ratings(
        user_id,
        {
            1: 4.5,
            2: 3.0,
            3: 5.0,
            4: 4.0,
            5: 2.5,
        },
    )

    assert count == 5
    assert onboarding.has_completed_ratings(user_id)


def test_rerating_same_movie_does_not_increase_count(tmp_path):
    onboarding, user_id = create_test_services(tmp_path)

    onboarding.save_ratings(user_id, {1: 3.0})
    count = onboarding.save_ratings(user_id, {1: 5.0})

    assert count == 1

def test_removing_rating_decreases_count(tmp_path):
    onboarding, user_id = create_test_services(tmp_path)

    onboarding.save_ratings(
        user_id,
        {
            1: 4.5,
            2: 3.0,
            3: 5.0,
        },
    )

    count = onboarding.remove_rating(
        user_id,
        movie_id=2,
    )

    assert count == 2
    assert onboarding.get_rating_count(user_id) == 2
    assert not onboarding.has_completed_ratings(user_id)

# ---------- pending onboarding step (issue #39) ----------

@pytest.mark.parametrize(
    "onboarding_complete,has_favorite_genres,expected",
    [
        (True, True, None),
        (True, False, None),
        (False, False, GENRES_STEP),
        (False, True, RATINGS_STEP),
    ],
)
def test_pending_onboarding_step(
    onboarding_complete, has_favorite_genres, expected
):
    # Act
    step = pending_onboarding_step(onboarding_complete, has_favorite_genres)

    # Assert
    assert step == expected


def test_rating_step_suggests_forty_movies():
    assert OnboardingService.SUGGESTED_MOVIES == 40
