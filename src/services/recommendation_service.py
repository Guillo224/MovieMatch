"""
recommendation_service.py - Personalized recommendations (issue #14).

Connects the recommendation engine (src/recommendation) with the
repositories: it loads the eligible catalog once, builds the feature
matrix, and ranks movies for a user (FR-05) or for a set of onboarding
picks (FR-08). The math itself never touches the database.
Issue #17 adds the Popular fallback for users without personalized results
and get_recommendations, the single entry point for the GUI.

Issue #24 adds get_similar_movies function for "More Like This" feature (FR-10).

Issue #35 makes the onboarding favorite genres count (FR-08): they build the
profile alone when there are no usable ratings and are blended with the
rating profile otherwise (see FAVORITE_GENRE_WEIGHT in src/recommendation).
"""

from src.database.favorite_genre_repository import FavoriteGenreRepository
from src.database.movie_repository import MovieRepository
from src.database.rating_repository import RatingRepository
from src.database.user_repository import UserRepository
from src.models.recommendation import Recommendation, RecommendationResult
from src.recommendation import (
    MIN_RATINGS,
    blend_profiles,
    build_feature_matrix,
    build_genre_profile,
    build_user_profile,
    cosine_scores,
    top_n,
    usable_favorite_genres,
    validate_feature_matrix,
)


def _check_n(n):
    if n < 1:
        raise ValueError("n must be at least 1.")


def _profile_or_none(build, values, matrix):
    # A profile that can't be built (nothing usable, bad rating) just
    # doesn't count, so the other profile or Popular can still answer.
    try:
        return build(values, matrix)
    except ValueError:
        return None


class RecommendationService:
    def __init__(self, movie_repository: MovieRepository,
                 rating_repository: RatingRepository, min_ratings=MIN_RATINGS,
                 user_repository: UserRepository | None = None,
                 favorite_genre_repository: FavoriteGenreRepository | None = None):
        self.movie_repository = movie_repository
        self.rating_repository = rating_repository
        self.min_ratings = min_ratings
        # Only needed by get_recommendations, to read onboarding_complete.
        self.user_repository = user_repository
        # Only needed by get_recommendations (#35). None means the favorite
        # genres are not used, which was the behavior before #35.
        self.favorite_genre_repository = favorite_genre_repository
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

    def get_recommendations(self, user_id, n=10):
        """Recommendations for the GUI: personalized or the Popular fallback.

        The profile comes from (FR-08, issue #35):
        - ratings and favorite genres → both, blended;
        - only ratings → the ratings;
        - only favorite genres → the favorite genres;
        - neither → Popular, without building the feature matrix.
        Ratings only count once onboarding is complete (the M2 design), and
        excluded genres never count as favorites. Movies the user already
        rated are never returned, in any mode.
        """
        _check_n(n)
        user = self._get_user(user_id)
        ratings = self._saved_ratings(user_id)
        rated_ids = set(ratings)
        profile_ratings = ratings if user.onboarding_complete else {}
        favorites = self._favorite_genres(user_id)

        if not profile_ratings and not favorites:
            return self._popular_result(n, rated_ids)

        items = self._personalized_items(profile_ratings, favorites, n, rated_ids)
        if items:
            return RecommendationResult(personalized=True, items=items)
        # Also reached when the user already rated every movie in the matrix
        # (issue #20): an empty "personalized" list would tell the GUI nothing.
        # Popular can still have movies that are not in the matrix.
        return self._popular_result(n, rated_ids)

    def _get_user(self, user_id):
        if self.user_repository is None:
            # A wiring mistake in main.py, not something the user can fix.
            raise RuntimeError("RecommendationService needs a user repository.")

        user = self.user_repository.get_user_by_id(user_id)
        if user is None:
            raise ValueError("User not found.")
        return user

    def _favorite_genres(self, user_id):
        if self.favorite_genre_repository is None:
            return set()
        return usable_favorite_genres(
            self.favorite_genre_repository.get_user_favorite_genres(user_id)
        )

    def _personalized_items(self, ratings, favorites, n, rated_ids):
        # Neither the ratings (for example, all below the 50-ratings
        # threshold) nor the favorites may build a profile. Popular is
        # still a useful answer, so the GUI never shows an error here.
        if not favorites:
            # Same path as before #35. Ratings only reach here when
            # onboarding is complete, so ratings.keys() are all rated movies.
            try:
                return self.recommend_from_ratings(ratings, n)
            except ValueError:
                return []

        profile = self._user_profile(ratings, favorites)
        if profile is None:
            return []
        return self._rank(profile, n, exclude_ids=rated_ids)

    def _user_profile(self, ratings, favorites):
        # The decision table in get_recommendations; None if no profile.
        matrix = self.feature_matrix
        rating_profile = _profile_or_none(build_user_profile, ratings, matrix)
        genre_profile = _profile_or_none(build_genre_profile, favorites, matrix)
        if rating_profile is None:
            return genre_profile
        if genre_profile is None:
            return rating_profile
        return blend_profiles(rating_profile, genre_profile)

    def _popular_result(self, n, rated_ids):
        return RecommendationResult(
            personalized=False, items=self.popular(n, exclude_ids=rated_ids)
        )

    def recommend_for_user(self, user_id, n=10):
        # Recommendations from the ratings the user already saved.
        return self.recommend_from_ratings(self._saved_ratings(user_id), n)

    def _saved_ratings(self, user_id):
        # {movie_id: rating} for everything the user has rated.
        return {
            rating.movie_id: rating.rating
            for rating in self.rating_repository.get_user_ratings(user_id)
        }

    def recommend_from_ratings(self, ratings, n=10):
        """Top n Recommendations for a {movie_id: rating} dict.

        Used directly by onboarding (FR-08), before the picks are saved.
        Movies in ratings are never recommended back.
        """
        _check_n(n)

        profile = build_user_profile(ratings, self.feature_matrix)
        return self._rank(profile, n, exclude_ids=ratings.keys())

    def _rank(self, profile, n, exclude_ids):
        # The n movies closest to a profile vector, as Recommendations.
        matrix = self.feature_matrix
        scores = cosine_scores(profile, matrix)
        ranked = top_n(scores, matrix, n, exclude_ids=exclude_ids)
        return self._to_recommendations(ranked)

    def get_similar_movies(self, movie_id, n=10):
        """"More Like This" (FR-10): the n movies most similar to movie_id.

        Uses the same feature matrix and cosine similarity as the
        personalized recommendations, so the scores mean the same thing.
        The selected movie is never part of its own results. A movie that
        is not in the matrix (fewer than min_ratings ratings, or no usable
        genres) gets an empty list, so the GUI can simply hide the panel.
        Movies with no genre in common are left out, so the list can be
        shorter than n, or empty. movie_id must be an int; a bool is
        rejected too, since True would otherwise be looked up as movie 1.
        """
        if isinstance(movie_id, bool) or not isinstance(movie_id, int):
            # Preserve the existing ValueError contract for invalid movie IDs.
            raise ValueError("movie_id must be an integer.")  # noqa: TRY004
        _check_n(n)

        matrix = self.feature_matrix
        if movie_id not in matrix.row_of:
            return []

        scores = cosine_scores(matrix.vector_for(movie_id), matrix)
        ranked = top_n(scores, matrix, n, exclude_ids={movie_id})
        # A score of 0 means there is no genre in common, so the movie
        # isn't similar at all.
        return self._to_recommendations(
            (similar_id, score) for similar_id, score in ranked if score > 0
        )

    def _to_recommendations(self, ranked):
        # (movie_id, score) pairs from top_n → Recommendations for the GUI.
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
        _check_n(n)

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
