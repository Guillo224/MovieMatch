
import pytest
from PyQt6.QtCore import Qt, QEvent
from PyQt6.QtGui import QKeyEvent, QPixmap, QColor
from PyQt6.QtWidgets import QApplication, QLabel, QWidget, QVBoxLayout

from src.models.movie import Movie
from src.ui.movie_card import MovieCard


def make_movie(movie_id=42):
    return SimpleNamespace(
        movie_id=movie_id,
        title=f"Movie {movie_id}",
        release_year=2020,
        genres=["Action", "Drama"],
        avg_rating=4.0,
        poster_path=None,
    )


@pytest.fixture(params=["list", "poster"])
def movie_card(qtbot, tmp_path, make_movie, request):
    card = MovieCard(
        movie=make_movie(),
        dataset_root=tmp_path,
        presentation=request.param,
    )

    qtbot.addWidget(card)
    card.show()

    return card


def test_movie_card_focus_policy(movie_card):
    assert (
        movie_card.focusPolicy()
        == Qt.FocusPolicy.StrongFocus
    )


def test_movie_card_accessible_name(movie_card):
    assert movie_card.accessibleName() == "Movie 42"


def test_movie_card_accessible_description(movie_card):
    description = movie_card.accessibleDescription()

    assert "Enter" in description
    assert "Space" in description


@pytest.mark.parametrize(
    "key",
    [
        Qt.Key.Key_Return,
        Qt.Key.Key_Enter,
        Qt.Key.Key_Space,
    ],
)
def test_keyboard_selection(movie_card, qtbot, key):
    with qtbot.waitSignal(
        movie_card.movie_selected,
        timeout=1000,
    ) as blocker:
        qtbot.keyClick(movie_card, key)

    assert blocker.args == [42]


@pytest.mark.parametrize(
    "key",
    [
        Qt.Key.Key_A,
        Qt.Key.Key_Escape,
        Qt.Key.Key_Left,
        Qt.Key.Key_Right,
    ],
)
def test_unrelated_keys_do_not_select(
    movie_card,
    qtbot,
    key,
):
    with qtbot.assertNotEmitted(
        movie_card.movie_selected
    ):
        qtbot.keyClick(movie_card, key)


@pytest.mark.parametrize(
    "key",
    [
        Qt.Key.Key_Return,
        Qt.Key.Key_Enter,
        Qt.Key.Key_Space,
    ],
)
def test_auto_repeat_does_not_select(
    movie_card,
    qtbot,
    key,
):
    event = QKeyEvent(
        QEvent.Type.KeyPress,
        key,
        Qt.KeyboardModifier.NoModifier,
        "",
        True,
        1,
    )

    with qtbot.assertNotEmitted(
        movie_card.movie_selected
    ):
        QApplication.sendEvent(movie_card, event)


def test_left_click_selects_movie(movie_card, qtbot):
    with qtbot.waitSignal(
        movie_card.movie_selected,
        timeout=1000,
    ) as blocker:
        qtbot.mouseClick(
            movie_card,
            Qt.MouseButton.LeftButton,
        )

    assert blocker.args == [42]


def test_right_click_does_not_select(movie_card, qtbot):
    with qtbot.assertNotEmitted(
        movie_card.movie_selected
    ):
        qtbot.mouseClick(
            movie_card,
            Qt.MouseButton.RightButton,
        )

@pytest.mark.parametrize("presentation", ["list", "poster"])
def test_movie_card_tab_navigation(
    qtbot, tmp_path, make_movie, presentation
):
    window = QWidget()
    layout = QVBoxLayout(window)

    first_card = MovieCard(
        make_movie(1),
        tmp_path,
        presentation=presentation,
    )

    second_card = MovieCard(
        make_movie(2),
        tmp_path,
        presentation=presentation,
    )

    layout.addWidget(first_card)
    layout.addWidget(second_card)

    qtbot.addWidget(window)
    window.show()
    window.activateWindow()

    first_card.setFocus()

    qtbot.waitUntil(
        lambda: first_card.hasFocus(),
        timeout=2000,
    )

    qtbot.keyClick(first_card, Qt.Key.Key_Tab)

    assert second_card.hasFocus()

    qtbot.keyClick(
        second_card,
        Qt.Key.Key_Tab,
        modifier=Qt.KeyboardModifier.ShiftModifier,
    )

    assert first_card.hasFocus()


def test_default_presentation_is_list(
    qtbot, tmp_path, make_movie
):
    card = MovieCard(make_movie(), tmp_path)
    qtbot.addWidget(card)

    assert card.presentation == "list"
    assert card.poster_label.width() == 100
    assert card.poster_label.height() == 150


def test_invalid_presentation(tmp_path, make_movie):
    with pytest.raises(ValueError, match="presentation"):
        MovieCard(
            make_movie(),
            tmp_path,
            presentation="invalid",
        )


def test_presentation_dimensions(movie_card):
    if movie_card.presentation == "poster":
        assert movie_card.width() == 184
        assert movie_card.height() == 360
        assert movie_card.poster_label.width() == 160
        assert movie_card.poster_label.height() == 240

    else:
        assert movie_card.poster_label.width() == 100
        assert movie_card.poster_label.height() == 150


def test_missing_poster_fallback(movie_card):
    assert movie_card.poster_label.text() == "No Poster"
    assert movie_card.poster_label.pixmap().isNull()


@pytest.mark.parametrize(
    "presentation, expected_width, expected_height",
    [
        ("list", 100, 150),
        ("poster", 160, 240),
    ],
)
def test_poster_loading_and_scaling(
    qtbot,
    tmp_path,
    make_movie,
    presentation,
    expected_width,
    expected_height,
):
    # Create a temporary poster with a 2:3 aspect ratio.
    original = QPixmap(400, 600)
    original.fill(QColor("#F97316"))

    poster_path = tmp_path / "test_poster.png"

    assert original.save(str(poster_path))

    movie = make_movie()
    movie.poster_path = "test_poster.png"

    card = MovieCard(
        movie,
        dataset_root=tmp_path,
        presentation=presentation,
    )

    qtbot.addWidget(card)

    pixmap = card.poster_label.pixmap()

    assert not pixmap.isNull()
    assert pixmap.width() == expected_width
    assert pixmap.height() == expected_height


@pytest.mark.parametrize("presentation", ["list", "poster"])
def test_nonexistent_poster_file(
    qtbot, tmp_path, make_movie, presentation
):
    movie = make_movie()
    movie.poster_path = "nonexistent.png"

    card = MovieCard(
        movie,
        dataset_root=tmp_path,
        presentation=presentation,
    )

    qtbot.addWidget(card)

    assert card.poster_label.text() == "No Poster"
    assert card.poster_label.pixmap().isNull()


def test_movie_card_hides_excluded_genres(qtbot, tmp_path):
    # Arrange
    movie = Movie(
        movie_id=7,
        title="The Dark Knight",
        release_year=2008,
        genres=["Action", "Crime", "IMAX"],
        avg_rating=4.2,
    )

    # Act
    card = MovieCard(movie=movie, dataset_root=tmp_path)
    qtbot.addWidget(card)

    # Assert
    texts = [label.text() for label in card.findChildren(QLabel)]
    assert "Genres: Action, Crime" in texts
    assert not any("IMAX" in text for text in texts)
