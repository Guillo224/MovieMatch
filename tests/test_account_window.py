from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from PyQt6.QtCore import Qt

from src.ui.account_window import AccountWindow
from src.ui.movie_card import MovieCard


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
def account(qtbot, tmp_path):
    user = SimpleNamespace(
        username="testuser",
        user_id=1,
    )

    service = Mock()
    service.get_watchlist.return_value = []

    window = AccountWindow(
        auth_service=Mock(),
        user=user,
        watchlist_service=service,
        dataset_root=tmp_path,
    )

    qtbot.addWidget(window)
    window.show()

    return window, service


def get_preview_cards(window):
    return [
        window.watchlist_layout.itemAt(i).widget()
        for i in range(window.watchlist_layout.count())
        if isinstance(
            window.watchlist_layout.itemAt(i).widget(),
            MovieCard,
        )
    ]


def test_empty_watchlist_preview(account):
    window, service = account

    window.refresh_watchlist_preview()

    assert "empty" in window.watchlist_status.text()
    assert window.watchlist_scroll.isHidden()
    assert get_preview_cards(window) == []

    service.get_watchlist.assert_called_once_with(1)


def test_watchlist_preview_displays_maximum_six_movies(account):
    window, service = account

    service.get_watchlist.return_value = [
        make_movie(i) for i in range(1, 9)
    ]

    window.refresh_watchlist_preview()

    cards = get_preview_cards(window)

    assert len(cards) == 6
    assert [card.movie.movie_id for card in cards] == [
        1, 2, 3, 4, 5, 6
    ]
    assert "8 saved movie(s)" in window.watchlist_status.text()
    assert not window.watchlist_scroll.isHidden()


def test_open_full_watchlist_emits_signal(account, qtbot):
    window, _ = account

    with qtbot.waitSignal(
        window.open_watchlist,
        timeout=1000,
    ):
        window.watchlist_button.click()


def test_preview_movie_selection_emits_signal(account, qtbot):
    window, service = account

    service.get_watchlist.return_value = [
        make_movie(42)
    ]

    window.refresh_watchlist_preview()

    card = get_preview_cards(window)[0]

    with qtbot.waitSignal(
        window.movie_selected,
        timeout=1000,
    ) as blocker:
        qtbot.mouseClick(
            card,
            Qt.MouseButton.LeftButton,
        )

    assert blocker.args == [42]


def test_watchlist_preview_refresh_replaces_old_movies(account):
    window, service = account

    service.get_watchlist.return_value = [
        make_movie(1),
        make_movie(2),
    ]

    window.refresh_watchlist_preview()

    service.get_watchlist.return_value = [
        make_movie(3)
    ]

    window.refresh_watchlist_preview()

    cards = get_preview_cards(window)

    assert len(cards) == 1
    assert cards[0].movie.movie_id == 3


def test_watchlist_preview_uses_current_user(account):
    window, service = account

    window.refresh_watchlist_preview()

    service.get_watchlist.assert_called_once_with(
        window.user.user_id
    )


def test_account_close_emits_signal(account, qtbot):
    window, _ = account

    with qtbot.waitSignal(
        window.window_closed,
        timeout=1000,
    ):
        window.close()


def test_account_buttons_activate_from_keyboard(account, qtbot):
    window, _ = account
    emitted = []
    window.logout_requested.connect(lambda: emitted.append("logout"))
    window.logout_button.setFocus()
    qtbot.keyClick(window.logout_button, Qt.Key.Key_Return)
    assert emitted == ["logout"]
    assert window.password_input.input.accessibleName() == "Password to confirm account deletion"
    assert window.delete_button.accessibleDescription()


def test_account_tab_order_and_escape(account, qtbot):
    window, _ = account
    window.activateWindow()
    window.catalog_button.setFocus()
    qtbot.wait(50)
    qtbot.keyClick(window.catalog_button, Qt.Key.Key_Tab)
    assert window.focusWidget() in (window.watchlist_scroll, window.watchlist_button)
    if window.watchlist_scroll.hasFocus():
        qtbot.keyClick(window.watchlist_scroll, Qt.Key.Key_Tab)
    assert window.watchlist_button.hasFocus()
    qtbot.keyClick(window.watchlist_button, Qt.Key.Key_Tab)
    assert window.password_input.input.hasFocus()
    qtbot.keyClick(window.password_input.input, Qt.Key.Key_Backtab)
    assert window.watchlist_button.hasFocus()
    back = []
    window.back_to_catalog.connect(lambda: back.append(True))
    qtbot.keyClick(window, Qt.Key.Key_Escape)
    assert back == [True]
