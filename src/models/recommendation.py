# recommendation.py python script
# One recommended movie and how well it matches the user (issue #14).

from dataclasses import dataclass

from src.models.movie import Movie


@dataclass
class Recommendation:
    movie: Movie
    # Cosine similarity with the user's profile, from 0.0 to 1.0.
    # Higher means the movie's genres match the user's taste better.
    score: float
