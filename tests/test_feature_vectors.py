# Issue #14: feature-vector generation and validation.
# Checklist items 1-4: which features represent a movie, the vector
# structure, building the vectors from the catalog, and validating them.

import sqlite3
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from db.db_init import DEFAULT_DB_PATH
from src.database.movie_repository import MovieRepository
from src.recommendation import (
    EXCLUDED_GENRES,
    MIN_RATINGS,
    build_feature_matrix,
    build_genre_vocabulary,
    validate_feature_matrix,
)

# Genres in the sample catalog, without IMAX and "(no genres listed)".
SAMPLE_GENRES = [
    "Action", "Adventure", "Animation", "Children", "Comedy", "Crime",
    "Documentary", "Fantasy", "Horror", "Mystery", "Romance", "Sci-Fi", "Thriller",
]
ZERO_VECTOR_IDS = {11, 12, 13}


@pytest.fixture
def matrix(sample_movies):
    return build_feature_matrix(sample_movies)


# ---------- vocabulary (the vector dimensions) ----------

def test_vocabulary_is_sorted_and_skips_excluded_genres(sample_movies):
    assert build_genre_vocabulary(sample_movies) == SAMPLE_GENRES


def test_vector_has_one_column_per_genre(matrix):
    assert matrix.genres == tuple(SAMPLE_GENRES)
    assert matrix.dimension == len(SAMPLE_GENRES)
    assert matrix.vectors.shape == (len(matrix), len(SAMPLE_GENRES))
    assert matrix.normalized.shape == matrix.vectors.shape


# ---------- vector values ----------

def test_vectors_only_contain_zero_and_one(matrix):
    assert set(np.unique(matrix.vectors)) <= {0, 1}


def test_vector_marks_exactly_the_movies_genres(matrix):
    vector = matrix.vector_for(7)  # Scream
    marked = {genre for genre, value in zip(matrix.genres, vector) if value == 1}
    assert marked == {"Horror", "Mystery", "Thriller"}


def test_imax_is_ignored_but_other_genres_kept(matrix):
    vector = matrix.vector_for(10)  # Planet Earth: Documentary|IMAX
    assert vector.sum() == 1
    assert vector[matrix.genres.index("Documentary")] == 1


def test_normalized_rows_have_length_one(matrix):
    assert np.allclose(np.linalg.norm(matrix.normalized, axis=1), 1.0)


# ---------- movies without valid genres ----------

def test_movies_without_valid_genres_are_excluded(matrix, sample_movies):
    assert set(matrix.excluded_ids) == ZERO_VECTOR_IDS
    assert ZERO_VECTOR_IDS.isdisjoint(matrix.row_of)
    assert len(matrix) == len(sample_movies) - len(ZERO_VECTOR_IDS)
    assert matrix.vectors.any(axis=1).all()


def test_vector_for_excluded_movie_raises(matrix):
    with pytest.raises(KeyError):
        matrix.vector_for(11)


# ---------- row order (tie-breaker) ----------

def test_rows_are_most_rated_first_regardless_of_input_order(sample_movies):
    matrix = build_feature_matrix(list(reversed(sample_movies)))
    counts = {movie.movie_id: movie.rating_count for movie in sample_movies}
    row_counts = [counts[int(movie_id)] for movie_id in matrix.movie_ids]
    assert row_counts == sorted(row_counts, reverse=True)


# ---------- validation ----------

def test_built_matrix_passes_validation(matrix):
    validate_feature_matrix(matrix)  # raises if something is wrong


def test_validation_rejects_non_binary_values(matrix):
    vectors = matrix.vectors.copy()
    vectors[0, 0] = 2
    with pytest.raises(ValueError):
        validate_feature_matrix(replace(matrix, vectors=vectors))


def test_validation_rejects_zero_rows(matrix):
    vectors = matrix.vectors.copy()
    vectors[0, :] = 0
    with pytest.raises(ValueError):
        validate_feature_matrix(replace(matrix, vectors=vectors))


def test_validation_rejects_wrong_shape(matrix):
    with pytest.raises(ValueError):
        validate_feature_matrix(replace(matrix, normalized=matrix.normalized[:, :-1]))


def test_duplicate_movies_are_rejected(sample_movies):
    with pytest.raises(ValueError):
        build_feature_matrix(sample_movies + [sample_movies[0]])


def test_catalog_without_valid_genres_is_rejected(sample_movies):
    with pytest.raises(ValueError):
        build_feature_matrix([movie for movie in sample_movies
                              if movie.movie_id in ZERO_VECTOR_IDS])


def test_excluded_genre_cannot_be_a_dimension(sample_movies):
    with pytest.raises(ValueError):
        build_feature_matrix(sample_movies, genres=["Horror", "IMAX"])


# ---------- real ml-32m catalog ----------
# Runs on the real database when it's on this computer, skipped otherwise.

REAL_DB = Path(DEFAULT_DB_PATH)


def real_catalog_is_loaded():
    if not REAL_DB.exists():
        return False
    connection = sqlite3.connect(REAL_DB)
    try:
        return connection.execute("SELECT COUNT(*) FROM movies").fetchone()[0] > 0
    except sqlite3.Error:
        return False
    finally:
        connection.close()


@pytest.mark.skipif(not real_catalog_is_loaded(),
                    reason="data/movies.db is missing or has no movies on this computer")
def test_real_catalog_vectors():
    movies = MovieRepository(REAL_DB).get_popular_movies(limit=-1, min_ratings=MIN_RATINGS)
    matrix = build_feature_matrix(movies)
    validate_feature_matrix(matrix)

    assert matrix.dimension == 18
    assert EXCLUDED_GENRES.isdisjoint(matrix.genres)
    assert len(matrix) + len(matrix.excluded_ids) == len(movies)
