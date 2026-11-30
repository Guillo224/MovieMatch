"""
test_rating_recommendation_flow.py - Issue #23.

Follows a rating from SQLite, through RatingRepository, into
RecommendationService.get_recommendations (the GUI entry point from #17).
Everything runs on a temporary database wired like main.py: one
RatingRepository shared by RatingService and RecommendationService.

Checklist items:
1. Saved ratings are retrieved for the active user.
2. Recommendation inputs match the stored ratings.
3. Rating updates are reflected in later recommendation requests.
4. Ratings and recommendations survive an application restart.
5. Data edge cases (no ratings, only below-threshold ratings) do not break
   the flow.
"""

import json  # the restart processes print their results as JSON
import subprocess  # separate Python processes simulate closing and reopening the app
import sys  # sys.executable gives the same Python that runs the tests
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from db.db_init import get_connection
from src.database.movie_repository import MovieRepository
from src.database.rating_repository import RatingRepository
from src.database.user_repository import UserRepository
from src.models.movie import Movie
from src.services.rating_service import RatingService
from src.services.recommendation_service import RecommendationService

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# A Horror movie below the 50-ratings threshold: it can be rated, but it is
# not in the recommendation matrix.
UNPOPULAR_HORROR = Movie(14, "Basement Tapes", 2019, rating_count=12, genres=["Horror"])

# Representative profiles over the shared sample_movies catalog (conftest.py).
# Halloween and The Shining loved, Grumpier Old Men disliked.
HORROR_FAN = {5: 5.0, 6: 4.5, 3: 1.0}
# Grumpier Old Men and Notting Hill, the two Comedy|Romance movies.
COMEDY_FAN = {3: 5.0, 9: 4.5}


@pytest.fixture
def db_path(tmp_path, sample_movies):
    # A fresh database for every test, so tests never touch data/movies.db.
    path = tmp_path / "flow_test.db"
    get_connection(str(path)).close()

    movie_repo = MovieRepository(path)
    for movie in sample_movies + [UNPOPULAR_HORROR]:
        movie_repo.save_movie(movie)
    return path


@pytest.fixture
def app(db_path):
    # Wired like main.py: the same RatingRepository feeds both services,
    # so what the detail window saves is what the recommender reads.
    users = UserRepository(db_path)
    rating_repository = RatingRepository(db_path)
    return SimpleNamespace(
        users=users,
        ratings=RatingService(rating_repository),
        recommendations=RecommendationService(
            MovieRepository(db_path), rating_repository, user_repository=users
        ),
    )


def make_user(app, username, ratings, onboarding_complete=True):
    # Creates a user and saves their ratings through RatingService, the same
    # path the GUI uses.
    user = app.users.create_user(username, "not-a-real-hash", "")
    if onboarding_complete:
        app.users.set_onboarding_complete(user.user_id)
    for movie_id, value in ratings.items():
        app.ratings.rate_movie(user.user_id, movie_id, value)
    return user.user_id


def stored(app, user_id):
    # The user's ratings as they are in the database: {movie_id: rating}.
    return {rating.movie_id: rating.rating for rating in app.ratings.get_user_ratings(user_id)}


def titles(result):
    return [item.movie.title for item in result.items]


def ids(result):
    return {item.movie.movie_id for item in result.items}


def ranked(items):
    # (movie_id, score) pairs, to compare two result lists exactly.
    return [(item.movie.movie_id, item.score) for item in items]


# ---------- item 1: saved ratings belong to the active user ----------

def test_each_user_gets_back_only_their_own_ratings(app):
    horror = make_user(app, "horrorfan", HORROR_FAN)
    comedy = make_user(app, "comedyfan", COMEDY_FAN)

    assert stored(app, horror) == HORROR_FAN
    assert stored(app, comedy) == COMEDY_FAN


def test_each_user_gets_recommendations_from_their_own_ratings(app):
    horror = make_user(app, "horrorfan", HORROR_FAN)
    comedy = make_user(app, "comedyfan", COMEDY_FAN)
    service = app.recommendations

    horror_result = service.get_recommendations(horror, n=2)
    comedy_result = service.get_recommendations(comedy, n=1)

    assert horror_result.personalized and comedy_result.personalized
    assert titles(horror_result) == ["Alien", "Scream"]
    # Toy Story is the only unrated movie that shares a genre (Comedy).
    assert titles(comedy_result) == ["Toy Story"]


def test_another_users_ratings_do_not_exclude_movies(app):
    horror = make_user(app, "horrorfan", HORROR_FAN)
    make_user(app, "comedyfan", COMEDY_FAN)

    result = app.recommendations.get_recommendations(horror, n=100)

    assert ids(result).isdisjoint(HORROR_FAN)
    # Notting Hill was rated by the comedy fan, not by the horror fan.
    assert 9 in ids(result)


# ---------- item 2: recommendation inputs match the stored ratings ----------

def test_recommendation_inputs_match_the_stored_ratings(app):
    user_id = make_user(app, "horrorfan", HORROR_FAN)
    service = app.recommendations
    # Wraps the real method, so it still runs but every call is recorded.
    spy = Mock(wraps=service.recommend_from_ratings)
    service.recommend_from_ratings = spy

    service.get_recommendations(user_id, n=5)

    spy.assert_called_once_with(HORROR_FAN, 5)
    assert spy.call_args.args[0] == stored(app, user_id)


def test_stored_ratings_give_the_same_results_as_the_same_ratings_in_memory(app):
    user_id = make_user(app, "horrorfan", HORROR_FAN)
    service = app.recommendations

    from_database = service.get_recommendations(user_id, n=5)
    from_memory = service.recommend_from_ratings(dict(HORROR_FAN), n=5)

    assert ranked(from_database.items) == ranked(from_memory)


# ---------- item 3: rating updates reach the next request ----------

def test_updated_ratings_change_the_next_recommendations(app):
    user_id = make_user(app, "horrorfan", HORROR_FAN)
    service = app.recommendations  # same instance for both requests

    before = service.get_recommendations(user_id, n=2)

    # The user changes their mind: Horror down, Comedy|Romance up.
    app.ratings.rate_movie(user_id, 5, 0.5)
    app.ratings.rate_movie(user_id, 6, 0.5)
    app.ratings.rate_movie(user_id, 3, 5.0)
    after = service.get_recommendations(user_id, n=2)

    assert titles(before) == ["Alien", "Scream"]
    assert titles(after)[0] == "Notting Hill"
    # Re-rating updates the row instead of adding a second one.
    assert len(app.ratings.get_user_ratings(user_id)) == 3
    assert stored(app, user_id) == {5: 0.5, 6: 0.5, 3: 5.0}


def test_new_and_removed_ratings_are_reflected(app):
    user_id = make_user(app, "horrorfan", HORROR_FAN)
    service = app.recommendations
    service.get_recommendations(user_id)  # builds and caches the matrix

    app.ratings.rate_movie(user_id, 8, 4.0)  # Alien, newly rated
    assert 8 not in ids(service.get_recommendations(user_id, n=100))

    app.ratings.remove_rating(user_id, 6)  # The Shining, rating removed
    assert 6 in ids(service.get_recommendations(user_id, n=100))


# ---------- item 4: ratings and recommendations survive a restart ----------

# Shared start of both "app sessions".
SETUP = """
import json, sys
from src.database.movie_repository import MovieRepository
from src.database.rating_repository import RatingRepository
from src.database.user_repository import UserRepository
from src.services.rating_service import RatingService
from src.services.recommendation_service import RecommendationService

db = sys.argv[1]
users = UserRepository(db)
rating_repository = RatingRepository(db)
rating_service = RatingService(rating_repository)
"""

# Shared end: print the stored ratings and the recommendations as JSON.
REPORT = """
service = RecommendationService(
    MovieRepository(db), rating_repository, user_repository=users
)
result = service.get_recommendations(user_id, n=5)
print(json.dumps({
    "ratings": sorted([r.movie_id, r.rating] for r in rating_service.get_user_ratings(user_id)),
    "personalized": result.personalized,
    "recommendations": [[item.movie.movie_id, float(item.score)] for item in result.items],
}))
"""

# First session: the user rates movies, sees recommendations, closes the app.
FIRST_RUN = SETUP + """
user_id = users.create_user("horrorfan", "not-a-real-hash", "").user_id
users.set_onboarding_complete(user_id)
for movie_id, value in [(5, 5.0), (6, 4.5), (3, 1.0)]:
    rating_service.rate_movie(user_id, movie_id, value)
""" + REPORT

# Second session: a brand new process with nothing in memory.
SECOND_RUN = SETUP + """
user_id = users.get_user_by_username("horrorfan").user_id
""" + REPORT


def _run(code, db_path):
    # Runs the code in a separate Python process from the project root.
    result = subprocess.run(
        [sys.executable, "-c", code, str(db_path)],
        cwd=PROJECT_ROOT,
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
    # If the process crashed, show its error in the test output.
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def test_ratings_and_recommendations_survive_a_restart(db_path):
    before = _run(FIRST_RUN, db_path)   # open the app, rate, close it
    after = _run(SECOND_RUN, db_path)   # open the app again

    assert before["ratings"] == [[3, 1.0], [5, 5.0], [6, 4.5]]
    assert before["personalized"]
    assert after == before


# ---------- item 5: data edge cases on a real database ----------

def test_onboarded_user_without_ratings_gets_popular(app):
    user_id = make_user(app, "newbie", {})

    result = app.recommendations.get_recommendations(user_id, n=3)

    assert not result.personalized
    # The three most rated eligible movies.
    assert titles(result) == ["Toy Story", "Alien", "Heat"]


def test_ratings_only_below_threshold_fall_back_to_popular(app):
    user_id = make_user(app, "niche", {UNPOPULAR_HORROR.movie_id: 5.0})

    result = app.recommendations.get_recommendations(user_id, n=3)

    assert not result.personalized
    assert UNPOPULAR_HORROR.movie_id not in ids(result)
    assert titles(result) == ["Toy Story", "Alien", "Heat"]


def test_below_threshold_ratings_do_not_change_personalized_results(app):
    plain = make_user(app, "horrorfan", HORROR_FAN)
    extra = make_user(app, "horrorfan2", {**HORROR_FAN, UNPOPULAR_HORROR.movie_id: 0.5})
    service = app.recommendations

    plain_result = service.get_recommendations(plain, n=5)
    extra_result = service.get_recommendations(extra, n=5)

    assert extra_result.personalized
    assert ranked(extra_result.items) == ranked(plain_result.items)