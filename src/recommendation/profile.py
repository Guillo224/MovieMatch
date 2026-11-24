"""
profile.py - User taste profile for the recommendation engine (issue #14).

The profile is the average of the feature vectors of the movies the user
rated, weighted by the user's own rating (FR-04, FR-05). It takes a plain
{movie_id: rating} dict, so it works with ratings from the database or with
the picks made on the onboarding screen before they are saved (FR-08).

Issue #35 adds the favorite genres chosen during onboarding (FR-08): they
become a genre profile of their own, used alone when the user has no usable
ratings and blended with the rating profile otherwise.
"""

import numpy as np

from src.recommendation.feature_vectors import EXCLUDED_GENRES

# Same limits as the CHECK on ratings.rating in db/schema.sql.
MIN_RATING = 0.5
MAX_RATING = 5.0

# Share of the favorite-genre profile in the blended profile (FR-08, #35):
#     profile = (1 - FAVORITE_GENRE_WEIGHT) * ratings_unit + FAVORITE_GENRE_WEIGHT * favorites_unit
# Both profiles are scaled to length 1 first, so the weight means the same
# for every user, whatever the number of genres in each profile. Ratings
# are concrete evidence of taste, so they keep most of the weight (0.7);
# the favorites still pull the results toward the genres the user picked.
FAVORITE_GENRE_WEIGHT = 0.3


def usable_favorite_genres(genres):
    """The favorite genres that can count, as a set.

    Drops EXCLUDED_GENRES ("IMAX", "(no genres listed)"): they are not
    vector dimensions, so a user who picked only those has no favorites.
    """
    return set(genres) - EXCLUDED_GENRES


def build_genre_profile(genres, matrix):
    """Multi-hot vector of the favorite genres, over the matrix columns.

    Excluded genres and genres that are not a column of the matrix are
    ignored. Raises ValueError if none of the genres can be used.
    """
    usable = usable_favorite_genres(genres)
    profile = np.array(
        [1.0 if genre in usable else 0.0 for genre in matrix.genres]
    )
    if not profile.any():
        raise ValueError("None of the favorite genres can be used.")
    return profile


def blend_profiles(rating_profile, genre_profile, weight=FAVORITE_GENRE_WEIGHT):
    """Weighted sum of the two profiles, each scaled to length 1 first.

    weight is the share of the genre profile, from 0.0 to 1.0.
    """
    if not 0.0 <= weight <= 1.0:
        raise ValueError("weight must be between 0.0 and 1.0.")
    return (1.0 - weight) * _unit(rating_profile) + weight * _unit(genre_profile)


def _unit(vector):
    vector = np.asarray(vector, dtype=np.float64)
    norm = np.linalg.norm(vector)
    if norm == 0:
        raise ValueError("Can't blend a profile with no genres.")
    return vector / norm


def build_user_profile(ratings, matrix):
    """Return the rating-weighted average genre vector of the rated movies.

    Ratings for movies that are not in the matrix (below the rating_count
    threshold, or without a valid genre) are ignored. Raises ValueError if
    a rating is out of range or no rated movie can be used.
    """
    if not ratings:
        raise ValueError("Rate at least one movie to get recommendations.")

    rows = []
    weights = []
    for movie_id, rating in ratings.items():
        if not MIN_RATING <= rating <= MAX_RATING:
            raise ValueError(
                f"Rating must be between {MIN_RATING} and {MAX_RATING}."
            )
        row = matrix.row_of.get(movie_id)
        if row is not None:
            rows.append(row)
            weights.append(rating)

    if not rows:
        raise ValueError(
            "None of the rated movies can be used for recommendations yet. "
            "Rate a few more popular movies."
        )

    return np.average(matrix.vectors[rows], axis=0, weights=weights)
