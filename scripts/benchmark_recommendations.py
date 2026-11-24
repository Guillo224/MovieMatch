"""
benchmark_recommendations.py - Recommendation performance baseline (issue #20).

Measures RecommendationService.get_recommendations and get_similar_movies
on the real catalog (data/movies.db), so #21 and #29 have numbers to compare
against. Run from the project root:

    python -m scripts.benchmark_recommendations
    python -m scripts.benchmark_recommendations --repeats 9 --n 10

Five scenarios, each repeated and reported as median / min / max:

  (a) cold:    the first personalized call on a new service, which loads the
               catalog and builds the feature matrix.
  (b) warm:    later personalized calls, reusing the cached matrix.
  (c) popular: the Popular fallback (onboarding not complete).
  (d) similar: More Like This (FR-10, issue #21) for the most-rated movie,
               reusing the cached matrix.
  (e) blended: ratings blended with favorite genres (FR-08, issue #35), on
               a service that reads favorite genres, matrix already cached.
               Added after (a)-(d), which are unchanged so they stay
               comparable with the documented baseline.

It creates a temporary user (onboarding complete, five ratings) and always
deletes it at the end; ON DELETE CASCADE removes its ratings and favorite
genres (saved for (e) only), and saving a
rating never changes the movies table, so the database is left as it was.
This is not a test: pytest does not collect it and CI never runs it.
"""

import argparse
import platform
import statistics
import subprocess
import sys
import time
import uuid
from pathlib import Path

import numpy as np

from src.database.favorite_genre_repository import FavoriteGenreRepository
from src.database.movie_repository import MovieRepository
from src.database.rating_repository import RatingRepository
from src.database.user_repository import UserRepository
from src.services.recommendation_service import RecommendationService

DEFAULT_DB_PATH = Path("data") / "movies.db"
MIN_REPEATS = 5
# Five popular movies with different ratings, like a user finishing onboarding.
ONBOARDING_RATINGS = (5.0, 4.5, 4.0, 3.5, 3.0)
# Favorite genres for (e); both are columns of the ml-32m feature matrix.
FAVORITE_GENRES = ("Comedy", "Horror")


def _git_commit():
    # Short hash plus "-dirty" when there are uncommitted changes.
    try:
        commit = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
        dirty = subprocess.run(
            ["git", "status", "--porcelain"],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"
    return f"{commit}-dirty" if dirty else commit


def _time_ms(call):
    start = time.perf_counter()
    result = call()
    return (time.perf_counter() - start) * 1000, result


def _summary(samples):
    return statistics.median(samples), min(samples), max(samples)


def _new_service(db_path, users, favorites=None):
    return RecommendationService(
        MovieRepository(db_path=db_path),
        RatingRepository(db_path=db_path),
        user_repository=users,
        favorite_genre_repository=favorites,
    )


def _create_benchmark_user(users, ratings, picks):
    # Onboarding complete with five ratings, like a user finishing FR-08.
    user = users.create_user(f"__bench_{uuid.uuid4().hex[:12]}", "bench", "bench")
    try:
        for movie, rating in zip(picks, ONBOARDING_RATINGS):
            ratings.rate_movie(user.user_id, movie.movie_id, rating)
        users.set_onboarding_complete(user.user_id)
    except BaseException:
        users.delete_user(user.user_id)
        raise
    return user


def _check_cleanup(users, ratings, favorites, user_id):
    # Confirm the cleanup really happened before reporting anything.
    if (users.get_user_by_id(user_id) is not None
            or ratings.count_user_ratings(user_id)
            or favorites.get_user_favorite_genres(user_id)):
        raise SystemExit(f"Cleanup failed: remove user {user_id} by hand.")


def _measure_cold(new_service, recommend, repeats):
    # (a) A new service each time, so every call builds the matrix.
    # From the second repeat on, the OS file cache is already warm.
    samples = []
    for _ in range(repeats):
        service = new_service()
        elapsed, result = _time_ms(lambda: recommend(service))
        if not result.personalized:
            raise SystemExit("Expected personalized results for the benchmark user.")
        samples.append(elapsed)
    return samples, service


def _measure_warm(service, recommend, repeats):
    # (b) Same service, matrix already cached by the cold call before it.
    return [_time_ms(lambda: recommend(service))[0] for _ in range(repeats)]


def _measure_popular(service, recommend, repeats):
    # (c) Popular: what a user who has not finished onboarding gets.
    recommend(service)  # untimed warm-up
    samples = []
    for _ in range(repeats):
        elapsed, result = _time_ms(lambda: recommend(service))
        if result.personalized:
            raise SystemExit("Expected the Popular fallback for the benchmark user.")
        samples.append(elapsed)
    return samples


def _measure_similar(service, find_similar, repeats):
    # (d) More Like This on the same service, matrix already cached.
    samples = []
    for _ in range(repeats):
        elapsed, result = _time_ms(lambda: find_similar(service))
        if not result:
            raise SystemExit("Expected similar movies for the benchmark movie.")
        samples.append(elapsed)
    return samples


def _measure_blended(service, recommend, repeats):
    # (e) Ratings blended with favorite genres. The untimed warm-up builds
    # the matrix, so this is a warm number, comparable with (b).
    recommend(service)
    missing = set(FAVORITE_GENRES) - set(service.feature_matrix.genres)
    if missing:
        raise SystemExit(f"Favorite genres not in the matrix: {sorted(missing)}.")
    samples = []
    for _ in range(repeats):
        elapsed, result = _time_ms(lambda: recommend(service))
        if not result.personalized:
            raise SystemExit("Expected blended results for the benchmark user.")
        samples.append(elapsed)
    return samples


def _onboarding_picks(db_path):
    # The five most-rated eligible movies; the first is also the
    # More Like This query in (d).
    picks = MovieRepository(db_path=db_path).get_popular_movies(
        limit=len(ONBOARDING_RATINGS)
    )
    if len(picks) < len(ONBOARDING_RATINGS):
        raise SystemExit("The catalog has fewer than five eligible movies.")
    return picks


def run_benchmark(db_path, repeats, n):
    users = UserRepository(db_path=db_path)
    ratings = RatingRepository(db_path=db_path)
    favorites = FavoriteGenreRepository(db_path=db_path)
    picks = _onboarding_picks(db_path)
    samples = {}
    user = _create_benchmark_user(users, ratings, picks)
    try:
        def recommend(service):
            return service.get_recommendations(user.user_id, n=n)

        def find_similar(service):
            return service.get_similar_movies(int(picks[0].movie_id), n=n)

        samples["cold"], service = _measure_cold(
            lambda: _new_service(db_path, users), recommend, repeats
        )
        samples["warm"] = _measure_warm(service, recommend, repeats)
        samples["similar"] = _measure_similar(service, find_similar, repeats)
        favorites.save_user_favorite_genres(user.user_id, list(FAVORITE_GENRES))
        samples["blended"] = _measure_blended(
            _new_service(db_path, users, favorites), recommend, repeats
        )
        users.set_onboarding_complete(user.user_id, complete=False)
        samples["popular"] = _measure_popular(service, recommend, repeats)
    finally:
        users.delete_user(user.user_id)
    _check_cleanup(users, ratings, favorites, user.user_id)

    results = {key: _summary(times) for key, times in samples.items()}
    results["catalog_size"] = len(service.feature_matrix.movie_ids)
    results["similar_to"] = picks[0].title
    return results


def print_report(results, repeats, n):
    print(f"Commit:   {_git_commit()}")
    print(f"Python:   {platform.python_version()} ({platform.python_implementation()})")
    print(f"NumPy:    {np.__version__}")
    print(f"Platform: {platform.platform()}")
    print(f"CPU:      {platform.processor() or 'unknown'}")
    print(f"Catalog:  {results['catalog_size']:,} movies in the feature matrix")
    print(f"Settings: {repeats} repeats, n={n}")
    print()
    print("| Scenario | Median (ms) | Min (ms) | Max (ms) |")
    print("|---|---:|---:|---:|")
    labels = {
        "cold": "(a) Personalized, cold (first call, builds matrix)",
        "warm": "(b) Personalized, warm (matrix cached)",
        "popular": "(c) Popular fallback",
        "similar": f"(d) More Like This, warm ({results['similar_to']})",
        "blended": "(e) Ratings + favorite genres, warm (matrix cached)",
    }
    for key, label in labels.items():
        median, low, high = results[key]
        print(f"| {label} | {median:.2f} | {low:.2f} | {high:.2f} |")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--db", type=Path, default=DEFAULT_DB_PATH,
                        help="SQLite database with the real catalog (default: data/movies.db)")
    parser.add_argument("--repeats", type=int, default=7,
                        help=f"repetitions per scenario, at least {MIN_REPEATS} (default: 7)")
    parser.add_argument("--n", type=int, default=10,
                        help="recommendations per call (default: 10)")
    args = parser.parse_args()

    if args.repeats < MIN_REPEATS:
        parser.error(f"--repeats must be at least {MIN_REPEATS}.")
    # Checked first: opening a missing path would create an empty database.
    if not args.db.is_file():
        parser.error(f"{args.db} not found. Build the dataset first (see issue #11).")

    results = run_benchmark(str(args.db), args.repeats, args.n)
    print_report(results, args.repeats, args.n)


if __name__ == "__main__":
    sys.exit(main())
