import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest

from src.models.movie import Movie
from src.ui.movie_card import MovieCard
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

def test_finish_emits_selected_ratings(qtbot):
    window = create_window(qtbot)

    window.rating_combos[2].setCurrentIndex(
        window.rating_combos[2].findData(5.0)
    )

    # Simulate the application confirming that the
    # onboarding completion requirements are satisfied.
    window.continue_button.setEnabled(True)

    with qtbot.waitSignal(
        window.ratings_submitted,
        timeout=1000,
    ) as signal:
        qtbot.mouseClick(
            window.continue_button,
            Qt.MouseButton.LeftButton,
        )

    assert signal.args == [{2: 5.0}]

def test_finish_disabled_initially(qtbot):
    # FR-08: Finish must remain disabled until the
    # onboarding requirements are satisfied.
    window = create_window(qtbot)

    assert not window.continue_button.isEnabled()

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

def test_browse_catalog_without_completing_onboarding(qtbot):
    # FR-08 (Issue #13): Users can leave onboarding
    # without rating five movies or enabling Finish.
    window = create_window(qtbot)

    assert window.get_selected_ratings() == {}
    assert not window.continue_button.isEnabled()


def test_keyboard_activates_onboarding_browse(qtbot):
    window = create_window(qtbot)
    window.show()
    emitted = []
    window.browse_requested.connect(lambda: emitted.append(True))
    window.browse_button.setFocus()
    QTest.keyClick(window.browse_button, Qt.Key.Key_Space)
    assert emitted == [True]
    assert window.rating_combos[1].accessibleName() == "Your rating for Toy Story"


def test_rating_onboarding_tab_traverses_card_controls(qtbot):
    window = create_window(qtbot)
    window.show()
    card = window.movie_scroll_area.findChildren(MovieCard)[0]
    qtbot.waitUntil(card.hasFocus)
    qtbot.keyClick(card, Qt.Key.Key_Tab)
    assert window.rating_combos[1].hasFocus()
    qtbot.keyClick(window.rating_combos[1], Qt.Key.Key_Backtab)
    assert card.hasFocus()

    with qtbot.waitSignal(
        window.browse_requested,
        timeout=1000,
    ):
        qtbot.mouseClick(
            window.browse_button,
            Qt.MouseButton.LeftButton,
        )

    # Browsing does not enable the Finish button.
    assert not window.continue_button.isEnabled()


# ---------- Back to Genres (issue #39) ----------

def test_back_button_returns_to_genre_selection(qtbot):
    # Arrange
    window = create_window(qtbot)
    window.show()

    # Act / Assert
    with qtbot.waitSignal(window.back_requested, timeout=1000):
        qtbot.mouseClick(window.back_button, Qt.MouseButton.LeftButton)

    assert window.back_button.text() == "Back to Genres"


@pytest.mark.parametrize(
    "key",
    [Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space],
)
def test_keyboard_activates_back_to_genres(qtbot, key):
    # Arrange
    window = create_window(qtbot)
    window.show()
    window.back_button.setFocus()

    # Act / Assert
    with qtbot.waitSignal(window.back_requested, timeout=1000):
        qtbot.keyClick(window.back_button, key)


def test_back_button_keeps_selected_ratings(qtbot):
    # Arrange
    window = create_window(qtbot)
    window.set_saved_ratings({1: 4.0})

    # Act
    window.back_button.click()

    # Assert
    assert window.get_selected_ratings() == {1: 4.0}


def test_footer_tab_order_is_back_browse_finish(qtbot):
    # Arrange
    window = create_window(qtbot)
    window.continue_button.setEnabled(True)
    window.show()
    window.back_button.setFocus()
    qtbot.waitUntil(window.back_button.hasFocus)

    # Act / Assert
    qtbot.keyClick(window.back_button, Qt.Key.Key_Tab)
    assert window.browse_button.hasFocus()

    qtbot.keyClick(window.browse_button, Qt.Key.Key_Tab)
    assert window.continue_button.hasFocus()

    qtbot.keyClick(window.continue_button, Qt.Key.Key_Backtab)
    qtbot.keyClick(window.browse_button, Qt.Key.Key_Backtab)
    assert window.back_button.hasFocus()


def test_escape_still_browses_the_catalog(qtbot):
    # Arrange
    window = create_window(qtbot)
    window.show()

    # Act / Assert
    with qtbot.waitSignal(window.browse_requested, timeout=1000):
        qtbot.keyClick(window, Qt.Key.Key_Escape)


# ---------- progress text (issue #39) ----------

@pytest.mark.parametrize(
    "count,expected_label,ready",
    [
        (0, "Movies rated: 0 / 5", False),
        (4, "Movies rated: 4 / 5", False),
        (5, "Movies rated: 5 / 5", True),
        (8, "Movies rated: 5 / 5", True),
    ],
)
def test_progress_says_when_finish_is_available(
    qtbot, count, expected_label, ready
):
    # Arrange
    window = create_window(qtbot)

    # Act
    window.set_progress(count, 5)

    # Assert
    assert window.progress_label.text() == expected_label
    assert (
        "You can finish now or keep rating."
        in window.progress_description.text()
    ) is ready
    assert "saved automatically" in window.progress_description.text()


def test_progress_hint_disappears_after_removing_a_rating(qtbot):
    # Arrange
    window = create_window(qtbot)
    window.set_progress(5, 5)

    # Act
    window.set_progress(4, 5)

    # Assert
    assert window.progress_description.text() == (
        "Your ratings are saved automatically."
    )
