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