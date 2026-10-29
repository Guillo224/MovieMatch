# Issue #17: the data objects RecommendationService returns to the GUI.
# Plain dataclasses, so no database is needed.

from src.models.movie import Movie
from src.models.recommendation import Recommendation, RecommendationResult


def test_popular_recommendation_has_no_score():
    recommendation = Recommendation(movie=Movie(1, "Toy Story", 1995))
    assert recommendation.score is None


def test_personalized_recommendation_keeps_its_score():
    recommendation = Recommendation(movie=Movie(1, "Toy Story", 1995), score=0.87)
    assert recommendation.score == 0.87


def test_results_do_not_share_the_same_items_list():
    first = RecommendationResult(personalized=False)
    second = RecommendationResult(personalized=False)

    first.items.append(Recommendation(movie=Movie(1, "Toy Story", 1995)))

    assert second.items == []
