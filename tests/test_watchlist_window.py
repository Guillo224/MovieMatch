from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from PyQt6.QtCore import Qt

from src.ui.movie_card import MovieCard
from src.ui.watchlist_window import WatchlistWindow


def make_movie(movie_id):
    return SimpleNamespace(
        movie_id=movie_id,
        title=f"Movie {movie_id}",
        release_year=2020,
        genres=["Action", "Drama"],
        avg_rating=4.0,
        poster_path=None,
    )


@pytest.fixture
def watchlist(qtbot, tmp_path):
    service = Mock()
    service.get_watchlist.return_value = []

    window = WatchlistWindow(
        watchlist_service=service,
        user_id=1,
        dataset_root=tmp_path,
    )

    qtbot.addWidget(window)
    window.show()

    return window, service


def get_movie_cards(window):
    return [
        window.movie_layout.itemAt(i).widget()
        for i in range(window.movie_layout.count())
        if isinstance(
            window.movie_layout.itemAt(i).widget(),
            MovieCard,
        )
    ]


def test_empty_watchlist(watchlist):
    window, service = watchlist

    window.refresh_watchlist()

    assert "empty" in window.status_label.text()
    assert window.scroll_area.isHidden()
    assert get_movie_cards(window) == []

    service.get_watchlist.assert_called_once_with(1)


def test_full_watchlist_displays_all_movies(watchlist):
    window, service = watchlist

    service.get_watchlist.return_value = [
        make_movie(i) for i in range(1, 9)
    ]

    window.refresh_watchlist()

    cards = get_movie_cards(window)

    assert len(cards) == 8
    assert [card.movie.movie_id for card in cards] == list(
        range(1, 9)
    )
    assert "8 saved movie(s)" in window.status_label.text()
    assert not window.scroll_area.isHidden()


def test_back_to_account_emits_signal(watchlist, qtbot):
    window, _ = watchlist

    with qtbot.waitSignal(
        window.back_to_account,
        timeout=1000,
    ):
        window.back_button.click()


def test_watchlist_movie_selection_emits_signal(
    watchlist,
    qtbot,
):
    window, service = watchlist

    service.get_watchlist.return_value = [
        make_movie(42)
    ]

    window.refresh_watchlist()

    card = get_movie_cards(window)[0]

    with qtbot.waitSignal(
        window.movie_selected,
        timeout=1000,
    ) as blocker:
        qtbot.mouseClick(
            card,
            Qt.MouseButton.LeftButton,
        )

    assert blocker.args == [42]


def test_watchlist_refresh_replaces_old_movies(watchlist):
    window, service = watchlist

    service.get_watchlist.return_value = [
        make_movie(1),
        make_movie(2),
    ]

    window.refresh_watchlist()

    service.get_watchlist.return_value = [
        make_movie(3)
    ]

    window.refresh_watchlist()

    cards = get_movie_cards(window)

    assert len(cards) == 1
    assert cards[0].movie.movie_id == 3


def test_watchlist_user_isolation(qtbot, tmp_path):
    service = Mock()

    movies_by_user = {
        1: [make_movie(10)],
        2: [make_movie(20), make_movie(21)],
    }

    service.get_watchlist.side_effect = (
        lambda user_id: movies_by_user[user_id]
    )

    first_window = WatchlistWindow(
        service,
        user_id=1,
        dataset_root=tmp_path,
    )

    second_window = WatchlistWindow(
        service,
        user_id=2,
        dataset_root=tmp_path,
    )

    qtbot.addWidget(first_window)
    qtbot.addWidget(second_window)

    first_window.refresh_watchlist()
    second_window.refresh_watchlist()

    first_ids = [
        card.movie.movie_id
        for card in get_movie_cards(first_window)
    ]

    second_ids = [
        card.movie.movie_id
        for card in get_movie_cards(second_window)
    ]

    assert first_ids == [10]
    assert second_ids == [20, 21]


def test_watchlist_keyboard_navigation_and_escape(watchlist, qtbot):
    window, service = watchlist
    service.get_watchlist.return_value = [make_movie(i) for i in range(3)]
    window.refresh_watchlist()
    qtbot.waitUntil(lambda: len(window.movie_navigator.cards) == 3)
    window.show()
    window.movie_navigator.focus_card(0)
    qtbot.waitUntil(lambda: window.movie_navigator.cards[0].hasFocus())
    qtbot.keyClick(window.movie_navigator.cards[0], Qt.Key.Key_Down)
    assert window.movie_navigator.cards[1].hasFocus()
    selected = []
    window.movie_selected.connect(selected.append)
    qtbot.keyClick(window.movie_navigator.cards[1], Qt.Key.Key_Space)
    assert selected == [1]
    back = []
    window.back_to_account.connect(lambda: back.append(True))
    qtbot.keyClick(window, Qt.Key.Key_Escape)
    assert back == [True]


def test_watchlist_close_emits_signal(watchlist, qtbot):
    window, _ = watchlist

    with qtbot.waitSignal(
        window.window_closed,
        timeout=1000,
    ):
        window.close()
