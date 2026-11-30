
from collections.abc import Callable
from pathlib import Path

from src.models.movie import Movie
from src.ui.movie_card import MovieCard


def create_movie_card(
    movie: Movie,
    dataset_root: str | Path,
    on_selected: Callable[[int], None],
    presentation: str = "list",
) -> MovieCard:
    """Create a movie card and connect its selection callback."""

    card = MovieCard(
        movie,
        dataset_root=dataset_root,
        presentation=presentation,
    )

    card.movie_selected.connect(on_selected)

    return card
