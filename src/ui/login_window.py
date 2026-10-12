from PyQt6.QtWidgets import (
    QWidget,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QMessageBox,
)

from src.services.auth_service import AuthService
from PyQt6.QtCore import pyqtSignal


class LoginWindow(QWidget):
    open_register = pyqtSignal()
    login_successful = pyqtSignal(object)

    def __init__(self, auth_service: AuthService):
        super().__init__()

        self.auth_service = auth_service

        self.setWindowTitle("Login")
        self.setMinimumWidth(350)

        # Username
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Username")

        # Password
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Password")
        self.password_input.setEchoMode(
            QLineEdit.EchoMode.Password
        )

        # Login button
        self.login_button = QPushButton("Login")
        self.login_button.clicked.connect(
            self.handle_login
        )

        # Register Button 
        self.register_button = QPushButton("Create Account")

        self.register_button.clicked.connect(
            self.open_register.emit
        )

        # Layout
        layout = QVBoxLayout()

        layout.addWidget(QLabel("Movie Recommendation System"))
        layout.addWidget(QLabel("Login"))
        layout.addWidget(self.username_input)
        layout.addWidget(self.password_input)
        layout.addWidget(self.login_button)
        layout.addWidget(self.register_button)

        self.setLayout(layout)

    def handle_login(self):
        username = self.username_input.text()
        password = self.password_input.text()

        try:
            user = self.auth_service.login_user(
                username,
                password,
            )

            QMessageBox.information(
                self,
                "Login Successful",
                f"Welcome, {user.username}!",
            )

            self.username_input.clear()
            self.password_input.clear()
            self.login_successful.emit(user)

        except ValueError as error:
            QMessageBox.warning(
                self,
                "Login Error",
                str(error),
            )

        except RuntimeError as error:
            QMessageBox.critical(
                self,
                "Login Error",
                str(error),
            )