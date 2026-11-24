from unittest.mock import Mock

from src.ui.login_window import LoginWindow
from PyQt6.QtWidgets import QLineEdit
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