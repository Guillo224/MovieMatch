import itertools
from types import SimpleNamespace
from unittest.mock import Mock  # Simulates behavior

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QLineEdit, QMessageBox

from src.ui.login_window import LoginWindow
from src.ui.register_window import RegisterWindow


def test_create_account_button_emits_signal(qtbot):
    auth_service = Mock()

    window = LoginWindow(auth_service)
    qtbot.addWidget(window)

    with qtbot.waitSignal(
        window.open_register,
        timeout=1000,
    ):
        window.register_button.click()


def test_registration_option_is_visible(qtbot):
    auth_service = Mock()

    window = LoginWindow(auth_service)
    qtbot.addWidget(window)
    window.show()

    assert window.register_button.isVisible()
    assert "Create" in window.register_button.text()

def test_login_password_cleared_on_registration_navigation(qtbot):
    auth_service = Mock()

    login = LoginWindow(auth_service)
    register = RegisterWindow(auth_service)

    qtbot.addWidget(login)
    qtbot.addWidget(register)

    def show_register():
        login.hide()
        register.show()

    login.open_register.connect(show_register)

    login.show()

    login.password_input.setText("password123")
    login.password_input.toggle_button.setChecked(True)

    login.register_button.click()

    assert not login.isVisible()
    assert register.isVisible()

    assert login.password_input.text() == ""
    assert (
        login.password_input.input.echoMode()
        == QLineEdit.EchoMode.Password
    )
    assert login.password_input.toggle_button.text() == "Show"


def test_registration_passwords_cleared_on_login_navigation(qtbot):
    auth_service = Mock()

    login = LoginWindow(auth_service)
    register = RegisterWindow(auth_service)

    qtbot.addWidget(login)
    qtbot.addWidget(register)

    def show_login():
        register.hide()
        login.show()

    register.back_to_login.connect(show_login)

    register.show()

    register.password_input.setText("password123")
    register.confirm_password_input.setText("password123")

    register.password_input.toggle_button.setChecked(True)
    register.confirm_password_input.toggle_button.setChecked(True)

    register.back_button.click()

    assert not register.isVisible()
    assert login.isVisible()

    for field in (
        register.password_input,
        register.confirm_password_input,
    ):
        assert field.text() == ""
        assert field.input.echoMode() == QLineEdit.EchoMode.Password
        assert field.toggle_button.text() == "Show"


@pytest.fixture
def login_window(qtbot):
    auth_service = Mock()

    auth_service.login_user.return_value = SimpleNamespace(
        user_id=1,
        username="testuser",
    )

    window = LoginWindow(auth_service)

    qtbot.addWidget(window)
    window.show()
    window.activateWindow()

    return window, auth_service


def test_login_initial_focus(login_window, qtbot):
    window, _ = login_window

    qtbot.waitUntil(
        lambda: window.username_input.hasFocus(),
        timeout=2000,
    )


def test_login_username_accessible_name(login_window):
    window, _ = login_window

    assert window.username_input.accessibleName() == "Username"


def test_login_tab_order(login_window, qtbot):
    window, _ = login_window

    widgets = [
        window.username_input,
        window.password_input.input,
        window.password_input.toggle_button,
        window.login_button,
        window.register_button,
    ]

    widgets[0].setFocus()

    qtbot.waitUntil(
        lambda: widgets[0].hasFocus(),
        timeout=2000,
    )

    for current, following in itertools.pairwise(widgets):
        qtbot.keyClick(current, Qt.Key.Key_Tab)
        assert following.hasFocus()


def test_login_reverse_tab_order(login_window, qtbot):
    window, _ = login_window

    widgets = [
        window.register_button,
        window.login_button,
        window.password_input.toggle_button,
        window.password_input.input,
        window.username_input,
    ]

    widgets[0].setFocus()

    qtbot.waitUntil(
        lambda: widgets[0].hasFocus(),
        timeout=2000,
    )

    for current, following in itertools.pairwise(widgets):
        qtbot.keyClick(
            current,
            Qt.Key.Key_Tab,
            modifier=Qt.KeyboardModifier.ShiftModifier,
        )

        assert following.hasFocus()


@pytest.mark.parametrize(
    "key",
    [
        Qt.Key.Key_Return,
        Qt.Key.Key_Enter,
        Qt.Key.Key_Space,
    ],
)
def test_keyboard_registration_navigation(
    login_window,
    qtbot,
    key,
):
    window, _ = login_window

    with qtbot.waitSignal(
        window.open_register,
        timeout=1000,
    ):
        qtbot.keyClick(window.register_button, key)


@pytest.mark.parametrize(
    "target",
    ["username", "password", "login_button"],
)
@pytest.mark.parametrize(
    "key",
    [
        Qt.Key.Key_Return,
        Qt.Key.Key_Enter,
    ],
)
def test_keyboard_login_submission(
    login_window,
    qtbot,
    monkeypatch,
    target,
    key,
):
    window, auth_service = login_window

    monkeypatch.setattr(
        QMessageBox,
        "information",
        Mock(),
    )

    window.username_input.setText("testuser")
    window.password_input.setText("MovieMatch123")

    widgets = {
        "username": window.username_input,
        "password": window.password_input.input,
        "login_button": window.login_button,
    }

    with qtbot.waitSignal(
        window.login_successful,
        timeout=1000,
    ) as blocker:
        qtbot.keyClick(widgets[target], key)

    auth_service.login_user.assert_called_once_with(
        "testuser",
        "MovieMatch123",
    )

    assert blocker.args == [
        auth_service.login_user.return_value
    ]

    assert window.username_input.text() == ""
    assert window.password_input.text() == ""


def test_failed_keyboard_login(
    login_window,
    qtbot,
    monkeypatch,
):
    window, auth_service = login_window

    auth_service.login_user.side_effect = ValueError(
        "Invalid username or password."
    )

    warning = Mock()

    monkeypatch.setattr(
        QMessageBox,
        "warning",
        warning,
    )

    window.username_input.setText("testuser")
    window.password_input.setText("wrongpassword")

    with qtbot.assertNotEmitted(window.login_successful):
        qtbot.keyClick(
            window.password_input.input,
            Qt.Key.Key_Return,
        )

    auth_service.login_user.assert_called_once_with(
        "testuser",
        "wrongpassword",
    )

    warning.assert_called_once_with(
        window,
        "Login Error",
        "Invalid username or password.",
    )
