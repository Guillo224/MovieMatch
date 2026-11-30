"""
Recommendation engine (issue #14): content-based filtering with cosine
similarity over multi-hot genre vectors. Pure NumPy logic with no database
access; RecommendationService in src/services loads the data.
"""

from src.recommendation.feature_vectors import (
    EXCLUDED_GENRES,
    MIN_RATINGS,
    FeatureMatrix,
    build_feature_matrix,
    build_genre_vocabulary,
    validate_feature_matrix,
)
from src.recommendation.profile import (
    FAVORITE_GENRE_WEIGHT,
    blend_profiles,
    build_genre_profile,
    build_user_profile,
    usable_favorite_genres,
)
from src.recommendation.similarity import cosine_scores, top_n

__all__ = [
    "EXCLUDED_GENRES",
    "FAVORITE_GENRE_WEIGHT",
    "MIN_RATINGS",
    "FeatureMatrix",
    "blend_profiles",
    "build_feature_matrix",
    "build_genre_profile",
    "build_genre_vocabulary",
    "build_user_profile",
    "cosine_scores",
    "top_n",
    "usable_favorite_genres",
    "validate_feature_matrix",
]
