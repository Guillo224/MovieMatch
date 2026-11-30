
import itertools
from unittest.mock import Mock

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QMessageBox

from src.services.auth_service import AuthService
from src.ui.register_window import RegisterWindow


@pytest.fixture
def register_window(qtbot):
    auth_service = Mock(spec=AuthService)

    window = RegisterWindow(auth_service)

    qtbot.addWidget(window)
    window.show()
    window.activateWindow()

    return window, auth_service


def test_register_initial_focus(register_window, qtbot):
    window, _ = register_window

    qtbot.waitUntil(
        lambda: window.username_input.hasFocus(),
        timeout=2000,
    )


def test_register_username_accessible_name(register_window):
    window, _ = register_window

    assert window.username_input.accessibleName() == "Username"

def test_password_hint_lists_the_registration_rules(register_window):
    window, _ = register_window

    hint = window.password_requirements.text()

    assert "At least 8 characters" in hint
    assert "Uppercase and lowercase letters" in hint
    assert "digit (0-9)" in hint
    assert "@ ! # $ % &" in hint
    assert "Different from your username" in hint

    # The bcrypt byte limit is enforced but not displayed.
    assert "72" not in hint

@pytest.mark.parametrize("reverse", [False, True])
def test_register_tab_order(register_window, qtbot, reverse):
    window, _ = register_window

    widgets = [
        window.username_input,
        window.password_input.input,
        window.password_input.toggle_button,
        window.confirm_password_input.input,
        window.confirm_password_input.toggle_button,
        window.register_button,
        window.back_button,
    ]

    modifier = Qt.KeyboardModifier.NoModifier

    if reverse:
        widgets.reverse()
        modifier = Qt.KeyboardModifier.ShiftModifier

    widgets[0].setFocus()

    qtbot.waitUntil(
        lambda: widgets[0].hasFocus(),
        timeout=2000,
    )

    for current, following in itertools.pairwise(widgets):
        qtbot.keyClick(
            current,
            Qt.Key.Key_Tab,
            modifier=modifier,
        )

        assert following.hasFocus()


@pytest.mark.parametrize(
    "key",
    [
        Qt.Key.Key_Return,
        Qt.Key.Key_Enter,
    ],
)
def test_enter_advances_registration_fields(
    register_window,
    qtbot,
    key,
):
    window, auth_service = register_window

    window.username_input.setFocus()

    qtbot.waitUntil(
        lambda: window.username_input.hasFocus(),
        timeout=2000,
    )

    qtbot.keyClick(window.username_input, key)
    assert window.password_input.input.hasFocus()

    qtbot.keyClick(window.password_input.input, key)
    assert window.confirm_password_input.input.hasFocus()

    auth_service.register_user.assert_not_called()


@pytest.mark.parametrize(
    "target",
    ["confirmation", "register_button"],
)
@pytest.mark.parametrize(
    "key",
    [
        Qt.Key.Key_Return,
        Qt.Key.Key_Enter,
    ],
)
def test_keyboard_registration_submission(
    register_window,
    qtbot,
    monkeypatch,
    target,
    key,
):
    window, auth_service = register_window

    information = Mock()

    monkeypatch.setattr(
        QMessageBox,
        "information",
        information,
    )

    window.username_input.setText("testuser")
    window.password_input.setText("MovieMatch123")
    window.confirm_password_input.setText("MovieMatch123")

    widgets = {
        "confirmation": window.confirm_password_input.input,
        "register_button": window.register_button,
    }

    qtbot.keyClick(widgets[target], key)

    auth_service.register_user.assert_called_once_with(
        "testuser",
        "MovieMatch123",
    )

    information.assert_called_once()

    assert window.username_input.text() == ""
    assert window.password_input.text() == ""
    assert window.confirm_password_input.text() == ""


def test_mismatched_passwords_keyboard_submission(
    register_window,
    qtbot,
    monkeypatch,
):
    window, auth_service = register_window

    warning = Mock()

    monkeypatch.setattr(
        QMessageBox,
        "warning",
        warning,
    )

    window.username_input.setText("testuser")
    window.password_input.setText("MovieMatch123")
    window.confirm_password_input.setText("Different123")

    qtbot.keyClick(
        window.confirm_password_input.input,
        Qt.Key.Key_Return,
    )

    auth_service.register_user.assert_not_called()

    warning.assert_called_once_with(
        window,
        "Registration Error",
        "Passwords do not match.",
    )


def test_failed_keyboard_registration(
    register_window,
    qtbot,
    monkeypatch,
):
    window, auth_service = register_window

    auth_service.register_user.side_effect = ValueError(
        "Username already exists."
    )

    warning = Mock()

    monkeypatch.setattr(
        QMessageBox,
        "warning",
        warning,
    )

    window.username_input.setText("testuser")
    window.password_input.setText("MovieMatch123")
    window.confirm_password_input.setText("MovieMatch123")

    qtbot.keyClick(
        window.confirm_password_input.input,
        Qt.Key.Key_Return,
    )

    auth_service.register_user.assert_called_once_with(
        "testuser",
        "MovieMatch123",
    )

    warning.assert_called_once_with(
        window,
        "Registration Error",
        "Username already exists.",
    )


@pytest.mark.parametrize(
    "key",
    [
        Qt.Key.Key_Return,
        Qt.Key.Key_Enter,
        Qt.Key.Key_Space,
    ],
)
def test_keyboard_back_to_login(
    register_window,
    qtbot,
    key,
):
    window, _ = register_window

    with qtbot.waitSignal(
        window.back_to_login,
        timeout=1000,
    ):
        qtbot.keyClick(window.back_button, key)


@pytest.mark.parametrize(
    "target",
    [
        "username",
        "password",
        "confirmation",
        "visibility_button",
        "register_button",
        "back_button",
    ],
)
def test_escape_returns_to_login(
    register_window,
    qtbot,
    target,
):
    window, auth_service = register_window

    widgets = {
        "username": window.username_input,
        "password": window.password_input.input,
        "confirmation": window.confirm_password_input.input,
        "visibility_button": window.password_input.toggle_button,
        "register_button": window.register_button,
        "back_button": window.back_button,
    }

    with qtbot.waitSignal(
        window.back_to_login,
        timeout=1000,
    ):
        qtbot.keyClick(
            widgets[target],
            Qt.Key.Key_Escape,
        )

    auth_service.register_user.assert_not_called()
