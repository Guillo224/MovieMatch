import pytest

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QLineEdit

from src.ui.password_field import PasswordField


def test_password_hidden_by_default(qtbot):
    field = PasswordField()
    qtbot.addWidget(field)

    assert field.input.echoMode() == QLineEdit.EchoMode.Password
    assert field.toggle_button.text() == "Show"
    assert not field.toggle_button.isChecked()


def test_password_can_be_revealed(qtbot):
    field = PasswordField()
    qtbot.addWidget(field)

    field.setText("MovieMatch123")

    qtbot.mouseClick(
        field.toggle_button,
        Qt.MouseButton.LeftButton,
    )

    assert field.input.echoMode() == QLineEdit.EchoMode.Normal
    assert field.toggle_button.text() == "Hide"
    assert field.text() == "MovieMatch123"


def test_password_can_be_hidden_again(qtbot):
    field = PasswordField()
    qtbot.addWidget(field)

    field.setText("MovieMatch123")

    qtbot.mouseClick(
        field.toggle_button,
        Qt.MouseButton.LeftButton,
    )

    qtbot.mouseClick(
        field.toggle_button,
        Qt.MouseButton.LeftButton,
    )

    assert field.input.echoMode() == QLineEdit.EchoMode.Password
    assert field.toggle_button.text() == "Show"
    assert field.text() == "MovieMatch123"


def test_clear_resets_password_visibility(qtbot):
    field = PasswordField()
    qtbot.addWidget(field)

    field.setText("MovieMatch123")
    field.toggle_button.setChecked(True)

    field.clear()

    assert field.text() == ""
    assert field.input.echoMode() == QLineEdit.EchoMode.Password
    assert field.toggle_button.text() == "Show"
    assert not field.toggle_button.isChecked()


def test_password_is_cleared_when_widget_hidden(qtbot):
    field = PasswordField()
    qtbot.addWidget(field)

    field.show()
    field.setText("MovieMatch123")
    field.toggle_button.setChecked(True)

    field.hide()

    assert field.text() == ""
    assert field.input.echoMode() == QLineEdit.EchoMode.Password
    assert field.toggle_button.text() == "Show"


def test_password_fields_are_independent(qtbot):
    password = PasswordField()
    confirmation = PasswordField()

    qtbot.addWidget(password)
    qtbot.addWidget(confirmation)

    password.setText("MovieMatch123")
    confirmation.setText("MovieMatch123")

    password.toggle_button.setChecked(True)

    assert password.input.echoMode() == QLineEdit.EchoMode.Normal
    assert confirmation.input.echoMode() == QLineEdit.EchoMode.Password
    assert confirmation.text() == "MovieMatch123"


@pytest.mark.parametrize(
    "key",
    [
        Qt.Key.Key_Return,
        Qt.Key.Key_Enter,
    ],
)
def test_password_return_pressed_signal(qtbot, key):
    field = PasswordField()
    qtbot.addWidget(field)
    field.show()

    field.setText("MovieMatch123")

    with qtbot.waitSignal(
        field.returnPressed,
        timeout=1000,
    ):
        qtbot.keyClick(field.input, key)


@pytest.mark.parametrize(
    "key",
    [
        Qt.Key.Key_Return,
        Qt.Key.Key_Enter,
        Qt.Key.Key_Space,
    ],
)
def test_password_keyboard_visibility_toggle(qtbot, key):
    field = PasswordField()
    qtbot.addWidget(field)
    field.show()

    field.setText("MovieMatch123")

    qtbot.keyClick(field.toggle_button, key)

    assert field.input.echoMode() == QLineEdit.EchoMode.Normal
    assert field.toggle_button.text() == "Hide"
    assert field.text() == "MovieMatch123"

    qtbot.keyClick(field.toggle_button, key)

    assert field.input.echoMode() == QLineEdit.EchoMode.Password
    assert field.toggle_button.text() == "Show"
    assert field.text() == "MovieMatch123"


@pytest.mark.parametrize(
    "placeholder",
    ["Password", "Confirm Password"],
)
def test_password_accessible_name(qtbot, placeholder):
    field = PasswordField(placeholder=placeholder)
    qtbot.addWidget(field)

    assert field.input.accessibleName() == placeholder


def test_visibility_button_accessible_name(qtbot):
    field = PasswordField()
    qtbot.addWidget(field)

    assert field.toggle_button.accessibleName() == "Show password"

    field.toggle_button.setChecked(True)

    assert field.toggle_button.accessibleName() == "Hide password"

    field.toggle_button.setChecked(False)

    assert field.toggle_button.accessibleName() == "Show password"


def test_password_focus_proxy(qtbot):
    field = PasswordField()
    qtbot.addWidget(field)

    assert field.focusProxy() is field.input


def test_password_tab_navigation(qtbot):
    field = PasswordField()
    qtbot.addWidget(field)

    field.show()
    field.activateWindow()
    field.setFocus()

    qtbot.waitUntil(
        lambda: field.input.hasFocus(),
        timeout=2000,
    )

    qtbot.keyClick(field.input, Qt.Key.Key_Tab)

    assert field.toggle_button.hasFocus()

    qtbot.keyClick(
        field.toggle_button,
        Qt.Key.Key_Tab,
        modifier=Qt.KeyboardModifier.ShiftModifier,
    )

    assert field.input.hasFocus()
