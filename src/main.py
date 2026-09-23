import sys

from PyQt6.QtWidgets import QApplication

from src.database.user_repository import UserRepository
from src.services.auth_service import AuthService
from src.ui.login_window import LoginWindow
from src.ui.register_window import RegisterWindow


def main():
    app = QApplication(sys.argv)

    repository = UserRepository()
    auth_service = AuthService(repository)

    login_window = LoginWindow(auth_service)
    register_window = RegisterWindow(auth_service)

    def show_register():
        login_window.hide()
        register_window.show()

    def show_login():
        register_window.hide()
        login_window.show()

    login_window.open_register.connect(show_register)
    register_window.back_to_login.connect(show_login)

    login_window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()