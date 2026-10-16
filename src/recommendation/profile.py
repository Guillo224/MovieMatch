"""
profile.py - User taste profile for the recommendation engine (issue #14).

The profile is the average of the feature vectors of the movies the user
rated, weighted by the user's own rating (FR-04, FR-05). It takes a plain
{movie_id: rating} dict, so it works with ratings from the database or with
the picks made on the onboarding screen before they are saved (FR-08).
"""

import numpy as np

# Same limits as the CHECK on ratings.rating in db/schema.sql.
MIN_RATING = 0.5
MAX_RATING = 5.0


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
