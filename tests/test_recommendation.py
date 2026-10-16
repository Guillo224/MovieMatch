# Issue #14: user profile, cosine similarity and ranking.
# Checklist items 5-6 and 8: the recommendation prototype, tested on a
# small sample with fixed ratings, and the pieces FR-10 will reuse.
# Nothing here uses the database.

import numpy as np
import pytest

from src.recommendation import (
    build_feature_matrix,
    build_user_profile,
    cosine_scores,
    top_n,
)

# Horror fan: loves two Horror movies, didn't like a romantic comedy.
HORROR_FAN = {5: 5.0, 6: 4.5, 3: 1.0}


@pytest.fixture
def matrix(sample_movies):
    return build_feature_matrix(sample_movies)


@pytest.fixture
def genres_of(sample_movies):
    return {movie.movie_id: set(movie.genres) for movie in sample_movies}


def recommend(ratings, matrix, n=10):
    profile = build_user_profile(ratings, matrix)
    return top_n(cosine_scores(profile, matrix), matrix, n, exclude_ids=ratings)


# ---------- user profile ----------

def test_profile_is_rating_weighted_average(matrix):
    profile = build_user_profile(HORROR_FAN, matrix)
    by_genre = dict(zip(matrix.genres, profile))

    total = 5.0 + 4.5 + 1.0
    assert by_genre["Horror"] == pytest.approx((5.0 + 4.5) / total)
    assert by_genre["Comedy"] == pytest.approx(1.0 / total)
    assert by_genre["Romance"] == pytest.approx(1.0 / total)
    assert by_genre["Action"] == 0


def test_profile_ignores_movies_without_a_vector(matrix):
    with_extra = {**HORROR_FAN, 11: 5.0, 999: 5.0}  # IMAX-only and unknown id
    assert np.allclose(build_user_profile(with_extra, matrix),
                       build_user_profile(HORROR_FAN, matrix))


def test_profile_needs_at_least_one_rating(matrix):
    with pytest.raises(ValueError):
        build_user_profile({}, matrix)


def test_profile_needs_a_usable_rating(matrix):
    with pytest.raises(ValueError):
        build_user_profile({11: 5.0, 12: 4.0}, matrix)


@pytest.mark.parametrize("rating", [0.0, 5.5, -1.0])
def test_profile_rejects_out_of_range_ratings(matrix, rating):
    with pytest.raises(ValueError):
        build_user_profile({5: rating}, matrix)


# ---------- cosine similarity ----------

def test_scores_one_per_movie_between_zero_and_one(matrix):
    scores = cosine_scores(build_user_profile(HORROR_FAN, matrix), matrix)
    assert scores.shape == (len(matrix),)
    assert ((scores >= 0) & (scores <= 1 + 1e-9)).all()


def test_identical_genres_score_one(matrix):
    scores = cosine_scores(matrix.vector_for(5), matrix)  # Halloween: Horror
    assert scores[matrix.row_of[6]] == pytest.approx(1.0)  # The Shining: Horror
    assert scores[matrix.row_of[4]] == pytest.approx(0.0)  # Heat: no Horror


def test_query_must_match_vector_dimension(matrix):
    with pytest.raises(ValueError):
        cosine_scores(np.ones(matrix.dimension + 1), matrix)


def test_zero_query_is_rejected(matrix):
    with pytest.raises(ValueError):
        cosine_scores(np.zeros(matrix.dimension), matrix)


# ---------- recommendations ----------

def test_horror_fan_gets_horror_recommendations(matrix, genres_of):
    top = recommend(HORROR_FAN, matrix, n=2)
    assert [movie_id for movie_id, _ in top] == [8, 7]  # Alien, Scream
    assert all("Horror" in genres_of[movie_id] for movie_id, _ in top)


def test_rated_movies_are_never_recommended(matrix):
    everything = recommend(HORROR_FAN, matrix, n=100)
    recommended = {movie_id for movie_id, _ in everything}
    assert recommended.isdisjoint(HORROR_FAN)
    assert len(everything) == len(matrix) - len(HORROR_FAN)


def test_movies_without_valid_genres_are_never_recommended(matrix):
    recommended = {movie_id for movie_id, _ in recommend(HORROR_FAN, matrix, n=100)}
    assert recommended.isdisjoint({11, 12, 13})


def test_results_are_sorted_by_score(matrix):
    scores = [score for _, score in recommend(HORROR_FAN, matrix, n=100)]
    assert scores == sorted(scores, reverse=True)


def test_ties_are_broken_by_rating_count(sample_movies):
    # Notting Hill (400 ratings) and Grumpier Old Men (200) have the same
    # genres, so the same score. The more rated one comes first, whatever
    # the input order.
    matrix = build_feature_matrix(list(reversed(sample_movies)))
    ranked = [movie_id for movie_id, _ in recommend({1: 4.0}, matrix, n=100)]
    assert ranked.index(9) < ranked.index(3)


def test_top_n_rejects_invalid_n(matrix):
    scores = cosine_scores(matrix.vector_for(5), matrix)
    with pytest.raises(ValueError):
        top_n(scores, matrix, 0)


# ---------- reuse for "More Like This" (FR-10) ----------

def test_movie_to_movie_similarity_reuses_the_same_pieces(matrix):
    scores = cosine_scores(matrix.vector_for(5), matrix)
    similar = top_n(scores, matrix, 3, exclude_ids={5})
    assert [movie_id for movie_id, _ in similar] == [6, 8, 7]  # Shining, Alien, Scream
