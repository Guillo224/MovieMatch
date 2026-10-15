"""
feature_vectors.py - Movie feature vectors for the recommendation engine (issue #14).

Each eligible movie becomes a multi-hot genre vector: one column per genre,
1 if the movie has that genre and 0 if it doesn't. The vectors are stacked
into one NumPy matrix that is built once and reused for every recommendation
(NFR-02), both for user profiles (FR-05, FR-08) and movie-to-movie
similarity (FR-10, "More Like This").

Nothing here touches the database: the functions take a list of Movie
objects, so the same code works with the real catalog or a test sample.
See docs/recommendation_engine.md for the assumptions behind the vectors.
"""

from dataclasses import dataclass

import numpy as np

# MovieLens tags that are not real genres, so they are not vector dimensions.
# "(no genres listed)" means the genre is unknown, and "IMAX" is a screening
# format, not a kind of movie.
EXCLUDED_GENRES = frozenset({"(no genres listed)", "IMAX"})

# Only movies with at least this many MovieLens ratings are recommended.
# Same threshold as MovieRepository.get_popular_movies.
MIN_RATINGS = 50


# eq=False because comparing NumPy arrays with == doesn't return a bool.
@dataclass(frozen=True, eq=False)
class FeatureMatrix:
    # Genre of each column, in alphabetical order.
    genres: tuple[str, ...]
    # MovieLens movie_id of each row.
    movie_ids: np.ndarray
    # The 0/1 multi-hot vectors, one row per movie.
    vectors: np.ndarray
    # The same rows scaled to length 1, so cosine similarity is a dot product.
    normalized: np.ndarray
    # movie_id -> row number, to find a movie's vector without searching.
    row_of: dict[int, int]
    # Movies that were left out because none of their genres is a dimension.
    excluded_ids: tuple[int, ...] = ()

    def __len__(self):
        return len(self.movie_ids)

    @property
    def dimension(self):
        return len(self.genres)

    def vector_for(self, movie_id):
        # The 0/1 vector of one movie, e.g. as the query for "More Like This".
        if movie_id not in self.row_of:
            raise KeyError(f"Movie {movie_id} has no feature vector.")
        return self.vectors[self.row_of[movie_id]]


def build_genre_vocabulary(movies):
    # Every genre used by the movies, minus the excluded ones, sorted so
    # the column order is always the same.
    genres = {genre for movie in movies for genre in movie.genres}
    return sorted(genres - EXCLUDED_GENRES)


def build_feature_matrix(movies, genres=None):
    """Turn a list of Movie objects into a FeatureMatrix.

    genres fixes the columns; when it's None they come from the movies.
    Movies left with an all-zero vector are dropped and listed in
    excluded_ids, because cosine similarity would divide by zero.
    """
    if genres is None:
        genres = build_genre_vocabulary(movies)
    genres = tuple(genres)
    if not genres:
        raise ValueError("There are no genres to build feature vectors from.")
    if EXCLUDED_GENRES & set(genres):
        raise ValueError("Excluded genres can't be used as vector dimensions.")

    movie_ids = [movie.movie_id for movie in movies]
    if len(set(movie_ids)) != len(movie_ids):
        raise ValueError("Each movie can only appear once in the feature matrix.")

    # Most rated first, then by movie_id. Ranking later uses a stable sort,
    # so movies with the same score keep this order: rating_count is the
    # tie-breaker (a popularity signal, not avg_rating).
    movies = sorted(movies, key=lambda movie: (-movie.rating_count, movie.movie_id))

    column_of = {genre: column for column, genre in enumerate(genres)}
    vectors = np.zeros((len(movies), len(genres)), dtype=np.uint8)
    for row, movie in enumerate(movies):
        for genre in movie.genres:
            column = column_of.get(genre)
            if column is not None:  # excluded or unknown genres are skipped
                vectors[row, column] = 1

    has_genres = vectors.any(axis=1)
    excluded_ids = tuple(
        movie.movie_id for movie, keep in zip(movies, has_genres) if not keep
    )
    kept_ids = np.array(
        [movie.movie_id for movie, keep in zip(movies, has_genres) if keep],
        dtype=np.int64,
    )
    vectors = vectors[has_genres]

    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    normalized = vectors / norms

    return FeatureMatrix(
        genres=genres,
        movie_ids=kept_ids,
        vectors=vectors,
        normalized=normalized,
        row_of={int(movie_id): row for row, movie_id in enumerate(kept_ids)},
        excluded_ids=excluded_ids,
    )


def validate_feature_matrix(matrix):
    """Check that a FeatureMatrix is usable. Raises ValueError if not."""
    rows = len(matrix.movie_ids)
    if rows == 0:
        raise ValueError("The feature matrix has no movies.")

    expected_shape = (rows, matrix.dimension)
    if matrix.vectors.shape != expected_shape or matrix.normalized.shape != expected_shape:
        raise ValueError(
            f"Expected vectors of shape {expected_shape}, got "
            f"{matrix.vectors.shape} and {matrix.normalized.shape}."
        )

    if EXCLUDED_GENRES & set(matrix.genres):
        raise ValueError("Excluded genres can't be used as vector dimensions.")

    if not np.isin(matrix.vectors, (0, 1)).all():
        raise ValueError("Feature vectors can only contain 0 and 1.")

    if not matrix.vectors.any(axis=1).all():
        raise ValueError("Every movie in the matrix needs at least one genre.")

    if len(set(matrix.row_of)) != rows or len(np.unique(matrix.movie_ids)) != rows:
        raise ValueError("Each movie can only appear once in the feature matrix.")

    if not np.allclose(np.linalg.norm(matrix.normalized, axis=1), 1.0):
        raise ValueError("Normalized vectors must have length 1.")
