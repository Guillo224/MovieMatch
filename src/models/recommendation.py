# recommendation.py python script
# One recommended movie and how well it matches the user (issue #14),
# plus the list the GUI receives from RecommendationService (issue #17).

from dataclasses import dataclass, field

from src.models.movie import Movie


@dataclass
class Recommendation:
    movie: Movie
    # Cosine similarity with the user's profile, from 0.0 to 1.0.
    # Higher means the movie's genres match the user's taste better.
    # None for Popular results, which are not ranked by similarity.
    score: float | None = None


@dataclass
class RecommendationResult:
    # True when the items are ranked from the user's profile: their own
    # ratings (FR-05), their favorite genres (FR-08, #35) or both.
    # False when they are the Popular fallback (FR-08).
    personalized: bool
    # A new empty list for each result, so they don't share the same one.
    items: list[Recommendation] = field(default_factory=list)
