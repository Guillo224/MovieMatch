"""
recommendation_service.py - Personalized recommendations (issue #14).

Connects the recommendation engine (src/recommendation) with the
repositories: it loads the eligible catalog once, builds the feature
matrix, and ranks movies for a user (FR-05) or for a set of onboarding
picks (FR-08). The math itself never touches the database.
Issue #17 adds the Popular fallback for users without personalized results.
"""

from src.database.movie_repository import MovieRepository
from src.database.rating_repository import RatingRepository
from src.models.recommendation import Recommendation
from src.recommendation import (
    MIN_RATINGS,
    build_feature_matrix,
    build_user_profile,
    cosine_scores,
    top_n,
    validate_feature_matrix,
)


class RecommendationService:
    def __init__(self, movie_repository: MovieRepository,
                 rating_repository: RatingRepository, min_ratings=MIN_RATINGS):
        self.movie_repository = movie_repository
        self.rating_repository = rating_repository
        self.min_ratings = min_ratings
        # Built on first use and kept for the rest of the session (NFR-02).
        self._matrix = None
        self._movies = {}

    @property
    def feature_matrix(self):
        if self._matrix is None:
            self._load_catalog()
        return self._matrix

    def _load_catalog(self):
        # limit=-1 means "no limit" in SQLite's LIMIT clause, so this returns
        # every movie with at least min_ratings ratings (~16,000 in ml-32m).
        movies = self.movie_repository.get_popular_movies(
            limit=-1, min_ratings=self.min_ratings
        )
        try:
            matrix = build_feature_matrix(movies)
            validate_feature_matrix(matrix)
        except ValueError as error:
            # Bad catalog data is not something the user can fix.
            raise RuntimeError(
                "The movie catalog could not be prepared for recommendations."
            ) from error

        self._movies = {movie.movie_id: movie for movie in movies}
        self._matrix = matrix

    def recommend_for_user(self, user_id, n=10):
        # Recommendations from the ratings the user already saved.
        ratings = {
            rating.movie_id: rating.rating
            for rating in self.rating_repository.get_user_ratings(user_id)
        }
        return self.recommend_from_ratings(ratings, n)

    def recommend_from_ratings(self, ratings, n=10):
        """Top n Recommendations for a {movie_id: rating} dict.

        Used directly by onboarding (FR-08), before the picks are saved.
        Movies in ratings are never recommended back.
        """
        if n < 1:
            raise ValueError("n must be at least 1.")

        matrix = self.feature_matrix
        profile = build_user_profile(ratings, matrix)
        scores = cosine_scores(profile, matrix)
        ranked = top_n(scores, matrix, n, exclude_ids=ratings.keys())
        return [
            Recommendation(movie=self._movies[movie_id], score=score)
            for movie_id, score in ranked
        ]

    def popular(self, n=10, exclude_ids=()):
        """Top n most-rated eligible movies, as Recommendations without a score.

        The fallback for users who cannot get personalized results yet
        (FR-08). It reads straight from the repository and never builds the
        feature matrix, so a new user sees results right away.
        """
        if n < 1:
            raise ValueError("n must be at least 1.")

        exclude_ids = set(exclude_ids)
        # Ask for extra rows so n movies are left after removing the excluded ones.
        movies = self.movie_repository.get_popular_movies(
            limit=n + len(exclude_ids), min_ratings=self.min_ratings
        )
        return [
            Recommendation(movie=movie)
            for movie in movies
            if movie.movie_id not in exclude_ids
        ][:n]
