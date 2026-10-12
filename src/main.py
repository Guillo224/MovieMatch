
import sys

from PyQt6.QtWidgets import QApplication

from src.database.user_repository import UserRepository
from src.services.auth_service import AuthService
from src.ui.login_window import LoginWindow
from src.ui.register_window import RegisterWindow
from src.ui.account_window import AccountWindow


def main():
    app = QApplication(sys.argv)

    repository = UserRepository()
    auth_service = AuthService(repository)

    login_window = LoginWindow(auth_service)
    register_window = RegisterWindow(auth_service)

    account_window = None

    def show_register():
        login_window.hide()
        register_window.show()

    def show_login():
        nonlocal account_window

        login_window.show()

        register_window.hide()

        if account_window is not None:
            account_window.close()
            account_window = None

    def show_account(user):
        nonlocal account_window

        account_window = AccountWindow(auth_service, user)

        account_window.account_deleted.connect(show_login)
        account_window.logout_requested.connect(show_login)

        account_window.show()
        login_window.hide()

    login_window.open_register.connect(show_register)
    login_window.login_successful.connect(show_account)
    register_window.back_to_login.connect(show_login)

    login_window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
