# movies.py python script
# Use for movie display in the software (Movielens)

from dataclasses import dataclass, field


@dataclass
class Movie:
    movie_id: int
    title: str
    release_year: int | None = None
    tmdb_id: int | None = None
    synopsis: str | None = None
    poster_path: str | None = None
    # MovieLens community average, only for display.
    # Not the user's own rating (that one lives in the ratings table).
    avg_rating: float | None = None
    rating_count: int = 0
    # A new empty list for each movie, so they don't share the same one.
    genres: list[str] = field(default_factory=list)
    # Up to 5 top-billed TMDB cast names (issue #5).
    cast_names: list[str] = field(default_factory=list)