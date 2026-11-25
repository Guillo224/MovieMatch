from PyQt6.QtWidgets import (
    QWidget,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QMessageBox,
)

from src.ui.password_field import PasswordField
from src.services.auth_service import AuthService
from PyQt6.QtCore import pyqtSignal


class RegisterWindow(QWidget):
    back_to_login = pyqtSignal()

    def __init__(self, auth_service: AuthService):
        super().__init__()

        self.auth_service = auth_service

        self.setWindowTitle("Create Account")
        self.setMinimumWidth(350)

        # Username
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Username")

        # Password
        self.password_input = PasswordField(
            placeholder="Password"
        )

        # Confirm password
        self.confirm_password_input = PasswordField(
            placeholder="Confirm Password"
        )

        # Register button
        self.register_button = QPushButton("Register")

        self.register_button.clicked.connect(
            self.handle_registration
        )

        # Login button
        self.back_button = QPushButton("Back to Login")
        
        self.back_button.clicked.connect(
            self.back_to_login.emit
        )

        self.password_requirements = QLabel(
            "Password requirements:\n"
            "• At least 8 characters\n"
            "• No more than 72 UTF-8 bytes"
        )

        self.password_requirements.setWordWrap(True)

        self.password_requirements.setStyleSheet(
            "font-size: 11px; color: gray;"
        )

        # Layout
        layout = QVBoxLayout()

        layout.addWidget(QLabel("Create an Account"))
        layout.addWidget(self.username_input)
        layout.addWidget(self.password_input)
        layout.addWidget(self.password_requirements)
        layout.addWidget(self.confirm_password_input)
        layout.addWidget(self.register_button)
        layout.addWidget(self.back_button)

        self.setLayout(layout)


    # ↓ __init__ ENDS HERE
    # ↓ handle_registration is still inside RegisterWindow

    def handle_registration(self):
        username = self.username_input.text()
        password = self.password_input.text()
        confirm_password = self.confirm_password_input.text()

        if password != confirm_password:
            QMessageBox.warning(
                self,
                "Registration Error",
                "Passwords do not match.",
            )
            return

        try:
            self.auth_service.register_user(
                username,
                password,
            )

            QMessageBox.information(
                self,
                "Registration Successful",
                "Your account has been created.",
            )

            self.username_input.clear()
            self.password_input.clear()
            self.confirm_password_input.clear()

        except ValueError as error:
            QMessageBox.warning(
                self,
                "Registration Error",
                str(error),
            )

        except RuntimeError as error:
            QMessageBox.critical(
                self,
                "Database Error",
                str(error),
            )