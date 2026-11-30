from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from PyQt6.QtCore import Qt

from src.services.errors import ServiceError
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
    assert window.saved_count_label.text() == "0"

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

    assert window.saved_count_label.text() == "8"

    assert all(
        card.presentation == "poster"
        for card in cards
    )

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

    assert window.saved_count_label.text() == "1"
    assert len(window.watchlist_navigator.cards) == 1
    assert window.watchlist_navigator.cards[0] is cards[0]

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

@pytest.mark.parametrize("movie_count", [0, 6])
def test_account_tab_order_and_escape(account, qtbot, movie_count):
    window, service = account

    service.get_watchlist.return_value = [
        make_movie(i)
        for i in range(1, movie_count + 1)
    ]

    window.refresh_watchlist_preview()

    window.activateWindow()
    window.catalog_button.setFocus()
    qtbot.wait(50)

    # Account settings should initially be collapsed.
    assert window.danger_panel.isHidden()

    # Catalog -> Logout
    qtbot.keyClick(window.catalog_button, Qt.Key.Key_Tab)
    assert window.logout_button.hasFocus()

    # Logout -> Full Watchlist
    qtbot.keyClick(window.logout_button, Qt.Key.Key_Tab)
    assert window.watchlist_button.hasFocus()

    # Full Watchlist -> Preview cards, if available
    current = window.watchlist_button

    for card in window.watchlist_navigator.cards:
        qtbot.keyClick(current, Qt.Key.Key_Tab)
        assert card.hasFocus()
        current = card

    # Preview collection -> Account Settings
    qtbot.keyClick(current, Qt.Key.Key_Tab)
    assert window.settings_button.hasFocus()

    # Hidden deletion controls must be skipped.
    qtbot.keyClick(window.settings_button, Qt.Key.Key_Tab)
    assert window.catalog_button.hasFocus()

    # Reverse navigation
    qtbot.keyClick(window.catalog_button, Qt.Key.Key_Backtab)
    assert window.settings_button.hasFocus()

    # Expand settings using the keyboard.
    qtbot.keyClick(window.settings_button, Qt.Key.Key_Return)

    assert not window.danger_panel.isHidden()
    assert window.password_input.input.hasFocus()

    # Password -> Visibility toggle -> Delete Account
    qtbot.keyClick(
        window.password_input.input,
        Qt.Key.Key_Tab,
    )
    assert window.password_input.toggle_button.hasFocus()

    qtbot.keyClick(
        window.password_input.toggle_button,
        Qt.Key.Key_Tab,
    )
    assert window.delete_button.hasFocus()

    # Escape returns to the catalog.
    back = []
    window.back_to_catalog.connect(lambda: back.append(True))

    qtbot.keyClick(window, Qt.Key.Key_Escape)

    assert back == [True]
    assert window.danger_panel.isHidden()

def test_account_settings_toggle(account, qtbot):
    window, _ = account

    assert window.danger_panel.isHidden()
    assert not window.settings_button.isChecked()

    # Expand settings.
    qtbot.mouseClick(
        window.settings_button,
        Qt.MouseButton.LeftButton,
    )

    assert window.settings_button.isChecked()
    assert not window.danger_panel.isHidden()
    assert window.settings_button.text() == "Hide Settings"

    # Enter sensitive data.
    window.password_input.input.setText("password123")

    # Collapse settings.
    qtbot.mouseClick(
        window.settings_button,
        Qt.MouseButton.LeftButton,
    )

    assert not window.settings_button.isChecked()
    assert window.danger_panel.isHidden()
    assert window.settings_button.text() == "Manage Account"
    assert window.password_input.text() == ""


def test_watchlist_preview_horizontal_navigation(
    account, qtbot
):
    window, service = account

    service.get_watchlist.return_value = [
        make_movie(i) for i in range(1, 7)
    ]

    window.refresh_watchlist_preview()

    cards = get_preview_cards(window)

    assert len(cards) == 6
    assert window.watchlist_navigator.orientation == "horizontal"

    window.activateWindow()
    cards[0].setFocus()

    qtbot.waitUntil(
        lambda: cards[0].hasFocus(),
        timeout=2000,
    )

    # Right arrow advances to the next card.
    qtbot.keyClick(cards[0], Qt.Key.Key_Right)
    assert cards[1].hasFocus()

    # Left arrow returns to the previous card.
    qtbot.keyClick(cards[1], Qt.Key.Key_Left)
    assert cards[0].hasFocus()

    # Cannot navigate before the first card.
    qtbot.keyClick(cards[0], Qt.Key.Key_Left)
    assert cards[0].hasFocus()

    # End jumps to the final card.
    qtbot.keyClick(cards[0], Qt.Key.Key_End)
    assert cards[-1].hasFocus()

    # Cannot navigate beyond the final card.
    qtbot.keyClick(cards[-1], Qt.Key.Key_Right)
    assert cards[-1].hasFocus()

    # Home returns to the first card.
    qtbot.keyClick(cards[-1], Qt.Key.Key_Home)
    assert cards[0].hasFocus()

    # Keyboard selection opens the focused movie.
    with qtbot.waitSignal(
        window.movie_selected,
        timeout=1000,
    ) as blocker:
        qtbot.keyClick(cards[0], Qt.Key.Key_Return)

    assert blocker.args == [1]

def test_watchlist_preview_loading_error(account):
    window, service = account

    # Populate the collection first.
    service.get_watchlist.return_value = [
        make_movie(1),
        make_movie(2),
    ]

    window.refresh_watchlist_preview()

    assert window.saved_count_label.text() == "2"

    # Simulate a subsequent service-layer failure.
    service.get_watchlist.side_effect = ServiceError(
        "Unable to retrieve movies"
    )

    window.refresh_watchlist_preview()

    assert window.saved_count_label.text() == "—"
    assert window.watchlist_status.text() == (
        "Unable to load your watchlist."
    )

    assert window.watchlist_scroll.isHidden()
    assert get_preview_cards(window) == []
    assert window.watchlist_navigator.cards == []

@pytest.mark.parametrize(
    "error_type",
    [RuntimeError, TypeError, AttributeError],
)
def test_watchlist_preview_propagates_unexpected_errors(
    account, error_type
):
    window, service = account

    service.get_watchlist.side_effect = error_type(
        "Unexpected programming error"
    )

    with pytest.raises(
        error_type,
        match="Unexpected programming error",
    ):
        window.refresh_watchlist_preview()