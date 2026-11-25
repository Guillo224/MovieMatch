from unittest.mock import Mock

import pytest

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QScrollArea,
)

from src.ui.movie_card import MovieCard
from src.ui.movie_list_navigator import MovieListNavigator


@pytest.fixture
def movie_list(qtbot, tmp_path, make_movie):
    scroll_area = QScrollArea()
    scroll_area.setWidgetResizable(True)
    scroll_area.resize(500, 300)

    container = QWidget()
    layout = QVBoxLayout(container)

    scroll_area.setWidget(container)

    navigator = MovieListNavigator(scroll_area)
    cards = []

    for index in range(5):
        movie = make_movie(index + 1)

        card = MovieCard(
            movie=movie,
            dataset_root=tmp_path,
        )

        layout.addWidget(card)
        navigator.add_card(card)

        cards.append(card)

    layout.addStretch()

    qtbot.addWidget(scroll_area)

    scroll_area.show()
    scroll_area.activateWindow()

    cards[0].setFocus()

    qtbot.waitUntil(
        lambda: cards[0].hasFocus(),
        timeout=2000,
    )

    return navigator, cards, scroll_area


def test_cards_are_registered(movie_list):
    navigator, cards, _ = movie_list

    assert navigator.cards == cards
    assert len(navigator.cards) == 5


@pytest.mark.parametrize(
    "start,key,expected",
    [
        (0, Qt.Key.Key_Down, 1),
        (1, Qt.Key.Key_Down, 2),
        (2, Qt.Key.Key_Up, 1),
        (1, Qt.Key.Key_Up, 0),
        (0, Qt.Key.Key_Up, 0),
        (4, Qt.Key.Key_Down, 4),
        (2, Qt.Key.Key_Home, 0),
        (2, Qt.Key.Key_End, 4),
    ],
)
def test_directional_navigation(
    movie_list,
    qtbot,
    start,
    key,
    expected,
):
    navigator, cards, _ = movie_list

    navigator.focus_card(start)

    assert cards[start].hasFocus()

    qtbot.keyClick(cards[start], key)

    assert cards[expected].hasFocus()


@pytest.mark.parametrize(
    "index,expected",
    [
        (-10, 0),
        (0, 0),
        (2, 2),
        (4, 4),
        (100, 4),
    ],
)
def test_focus_card_respects_boundaries(
    movie_list,
    index,
    expected,
):
    navigator, cards, _ = movie_list

    navigator.focus_card(index)

    assert cards[expected].hasFocus()


def test_focused_card_is_scrolled_into_view(
    movie_list,
    monkeypatch,
):
    navigator, cards, scroll_area = movie_list

    ensure_visible = Mock(
        wraps=scroll_area.ensureWidgetVisible
    )

    monkeypatch.setattr(
        scroll_area,
        "ensureWidgetVisible",
        ensure_visible,
    )

    navigator.focus_card(4)

    ensure_visible.assert_any_call(cards[4])

    assert cards[4].hasFocus()


@pytest.mark.parametrize(
    "key",
    [
        Qt.Key.Key_Return,
        Qt.Key.Key_Enter,
        Qt.Key.Key_Space,
    ],
)
def test_movie_selection_remains_functional(
    movie_list,
    qtbot,
    key,
):
    navigator, cards, _ = movie_list

    navigator.focus_card(2)

    with qtbot.waitSignal(
        cards[2].movie_selected,
        timeout=1000,
    ) as blocker:
        qtbot.keyClick(cards[2], key)

    assert blocker.args == [3]


def test_clear_removes_registered_cards(movie_list):
    navigator, _, _ = movie_list

    navigator.clear()

    assert navigator.cards == []


def test_empty_navigator_handles_focus_request(movie_list):
    navigator, _, _ = movie_list

    navigator.clear()

    navigator.focus_card(0)
    navigator.focus_card(-1)
    navigator.focus_card(100)

    assert navigator.cards == []


def test_cards_can_be_registered_after_clear(movie_list):
    navigator, cards, _ = movie_list

    navigator.clear()

    navigator.add_card(cards[1])
    navigator.add_card(cards[3])

    assert navigator.cards == [
        cards[1],
        cards[3],
    ]

    navigator.focus_card(1)

    assert cards[3].hasFocus()


def test_cleared_cards_no_longer_use_navigator(
    movie_list,
    qtbot,
    monkeypatch,
):
    navigator, cards, _ = movie_list

    navigator.clear()

    focus_card = Mock()

    monkeypatch.setattr(
        navigator,
        "focus_card",
        focus_card,
    )

    cards[0].setFocus()

    qtbot.keyClick(
        cards[0],
        Qt.Key.Key_Down,
    )

    focus_card.assert_not_called()


@pytest.mark.parametrize(
    "key,expected_index",
    [(Qt.Key.Key_Right, 1), (Qt.Key.Key_Left, 0)],
)
def test_horizontal_navigation(movie_list, qtbot, key, expected_index):
    from src.ui.movie_list_navigator import MovieListNavigator
    navigator, cards, scroll_area = movie_list
    navigator.clear()
    horizontal = MovieListNavigator(scroll_area, orientation="horizontal")
    for card in cards:
        horizontal.add_card(card)
    start_index = 1 if key == Qt.Key.Key_Left else 0
    horizontal.focus_card(start_index)
    qtbot.keyClick(cards[start_index], key)
    assert cards[expected_index].hasFocus()


def test_horizontal_navigation_does_not_intercept_vertical_arrows(movie_list, qtbot):
    from src.ui.movie_list_navigator import MovieListNavigator
    navigator, cards, scroll_area = movie_list
    navigator.clear()
    horizontal = MovieListNavigator(scroll_area, orientation="horizontal")
    for card in cards:
        horizontal.add_card(card)
    horizontal.focus_card(0)
    qtbot.keyClick(cards[0], Qt.Key.Key_Down)
    assert cards[0].hasFocus()
