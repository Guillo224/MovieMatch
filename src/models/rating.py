# rating.py python script

# This script implements the rating functionalities for
# the Movielens software
# It lets the user rate a movie over again and replaces a previous given score
# Adds user rating to the media that is qualified
# All user ratings, incluiding the more recent ones
# Counts amount of ratings as well as the option to delete that rating that was given

from dataclasses import dataclass


@dataclass(frozen=True)
class Rating:
    user_id: int
    movie_id: int
    # The user's own rating, from 0.5 to 5.0.
    rating: float
    # When it was saved (set by the database).
    rated_at: str | None = None