from PyQt6.QtCore import Qt

from src.models.movie import Movie
from src.ui.movie_rating_onboarding_window import (
    MovieRatingOnboardingWindow,
)


def create_window(qtbot):
    movies = [
        Movie(movie_id=1, title="Toy Story"),
        Movie(movie_id=2, title="Jumanji"),
        Movie(movie_id=3, title="The Matrix"),
        Movie(movie_id=4, title="Shrek"),
        Movie(movie_id=5, title="Finding Nemo"),
    ]

    window = MovieRatingOnboardingWindow(movies)
    qtbot.addWidget(window)

    return window


def test_displays_movies(qtbot):
    window = create_window(qtbot)

    assert len(window.rating_combos) == 5
    assert 1 in window.rating_combos
    assert 5 in window.rating_combos


def test_rating_options(qtbot):
    window = create_window(qtbot)

    combo = window.rating_combos[1]

    assert combo.count() == 10
    assert combo.itemData(0) == 0.5
    assert combo.itemData(9) == 5.0


def test_no_ratings_selected_initially(qtbot):
    window = create_window(qtbot)

    assert window.get_selected_ratings() == {}


def test_collects_selected_ratings(qtbot):
    window = create_window(qtbot)

    window.rating_combos[1].setCurrentIndex(
        window.rating_combos[1].findData(4.5)
    )
    window.rating_combos[3].setCurrentIndex(
        window.rating_combos[3].findData(3.0)
    )

    assert window.get_selected_ratings() == {
        1: 4.5,
        3: 3.0,
    }


def test_continue_emits_selected_ratings(qtbot):
    window = create_window(qtbot)

    window.rating_combos[2].setCurrentIndex(
        window.rating_combos[2].findData(5.0)
    )

    with qtbot.waitSignal(
        window.ratings_submitted,
        timeout=1000,
    ) as signal:
        qtbot.mouseClick(
            window.continue_button,
            Qt.MouseButton.LeftButton,
        )

    assert signal.args == [{2: 5.0}]

def test_restores_saved_ratings(qtbot):
    window = create_window(qtbot)

    movie_ids = list(window.rating_combos.keys())

    saved_ratings = {
        movie_ids[0]: 4.5,
        movie_ids[1]: 3.0,
    }

    window.set_saved_ratings(saved_ratings)

    assert window.get_selected_ratings() == saved_ratings


def test_clears_previous_user_ratings(qtbot):
    window = create_window(qtbot)

    movie_id = next(iter(window.rating_combos))

    window.set_saved_ratings({movie_id: 5.0})
    assert window.get_selected_ratings() == {movie_id: 5.0}

    window.set_saved_ratings({})

    assert window.get_selected_ratings() == {}