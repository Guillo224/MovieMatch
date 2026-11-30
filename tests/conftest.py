# Shared fixtures for the recommendation engine tests (issue #14).

from types import SimpleNamespace

import pytest

from src.models.movie import Movie


@pytest.fixture
def sample_movies():
    # Small catalog shaped like the eligible ml-32m movies: a Horror group,
    # family movies, two Comedy|Romance movies with the same genres (to test
    # ties), and the cases that end up with no vector: only IMAX, only
    # "(no genres listed)", and no genres at all.
    return [
        Movie(1, "Toy Story", 1995, rating_count=1000,
              genres=["Adventure", "Animation", "Children", "Comedy", "Fantasy"]),
        Movie(2, "Jumanji", 1995, rating_count=500,
              genres=["Adventure", "Children", "Fantasy"]),
        Movie(3, "Grumpier Old Men", 1995, rating_count=200,
              genres=["Comedy", "Romance"]),
        Movie(4, "Heat", 1995, rating_count=900,
              genres=["Action", "Crime", "Thriller"]),
        Movie(5, "Halloween", 1978, rating_count=600, genres=["Horror"]),
        Movie(6, "The Shining", 1980, rating_count=800, genres=["Horror"]),
        Movie(7, "Scream", 1996, rating_count=700,
              genres=["Horror", "Mystery", "Thriller"]),
        Movie(8, "Alien", 1979, rating_count=950, genres=["Horror", "Sci-Fi"]),
        Movie(9, "Notting Hill", 1999, rating_count=400,
              genres=["Comedy", "Romance"]),
        Movie(10, "Planet Earth", 2006, rating_count=100,
              genres=["Documentary", "IMAX"]),
        Movie(11, "IMAX Space Station", 2002, rating_count=60, genres=["IMAX"]),
        Movie(12, "Untitled Short", 2015, rating_count=55,
              genres=["(no genres listed)"]),
        Movie(13, "Lost Film", 1920, rating_count=70, genres=[]),
    ]

@pytest.fixture
def make_movie():
    """Factory for creating movie objects for GUI tests."""

    def factory(movie_id=42):
        return SimpleNamespace(
            movie_id=movie_id,
            title=f"Movie {movie_id}",
            release_year=2020,
            genres=["Action", "Drama"],
            avg_rating=4.0,
            poster_path=None,
        )

    return factory