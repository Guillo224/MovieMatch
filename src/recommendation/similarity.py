"""
similarity.py - Cosine similarity and ranking (issue #14, NFR-02).

The query can be a user profile (FR-05, FR-08) or the vector of one movie
(FR-10, "More Like This"); both are scored the same way against the whole
FeatureMatrix with one matrix product, without a Python loop per movie.
"""

import numpy as np


def cosine_scores(query_vector, matrix):
    """Cosine similarity between query_vector and every movie in the matrix.

    Returns one score per row, in the same order as matrix.movie_ids.
    The matrix rows are already length 1, so only the query is normalized.
    """
    query = np.asarray(query_vector, dtype=np.float64)
    if query.shape != (matrix.dimension,):
        raise ValueError(
            f"Query vector must have {matrix.dimension} values, got shape {query.shape}."
        )

    norm = np.linalg.norm(query)
    if norm == 0:
        raise ValueError("Can't compare a vector with no genres.")

    return matrix.normalized @ (query / norm)


def top_n(scores, matrix, n, exclude_ids=()):
    """The n best (movie_id, score) pairs, highest score first.

    Movies in exclude_ids (e.g. the ones the user already rated) are left
    out. The sort is stable, so ties keep the matrix row order, which is
    most rated first (see build_feature_matrix).
    """
    if n < 1:
        raise ValueError("n must be at least 1.")

    keep = np.ones(len(scores), dtype=bool)
    excluded_rows = [matrix.row_of[movie_id] for movie_id in exclude_ids
                     if movie_id in matrix.row_of]
    keep[excluded_rows] = False

    order = np.argsort(-scores, kind="stable")
    best = order[keep[order]][:n]
    return [(int(matrix.movie_ids[row]), float(scores[row])) for row in best]
