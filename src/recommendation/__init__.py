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
from src.recommendation.profile import build_user_profile
from src.recommendation.similarity import cosine_scores, top_n

__all__ = [
    "EXCLUDED_GENRES",
    "MIN_RATINGS",
    "FeatureMatrix",
    "build_feature_matrix",
    "build_genre_vocabulary",
    "validate_feature_matrix",
    "build_user_profile",
    "cosine_scores",
    "top_n",
]
