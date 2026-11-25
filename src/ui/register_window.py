
from PyQt6.QtWidgets import (
    QWidget,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QMessageBox,
)
from PyQt6.QtCore import pyqtSignal, Qt

from src.ui.password_field import PasswordField
from src.ui.keyboard_button import KeyboardButton
from src.services.auth_service import AuthService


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
        self.username_input.setAccessibleName("Username")

        # Password
        self.password_input = PasswordField(
            placeholder="Password"
        )

        # Confirm password
        self.confirm_password_input = PasswordField(
            placeholder="Confirm Password"
        )

        # Register button
        self.register_button = KeyboardButton("Register")

        self.register_button.clicked.connect(
            self.handle_registration
        )

        # Back to login button
        self.back_button = KeyboardButton("Back to Login")

        self.back_button.clicked.connect(
            self.back_to_login.emit
        )

        # Keyboard navigation between inputs
        self.username_input.returnPressed.connect(
            self.password_input.input.setFocus
        )

        self.password_input.returnPressed.connect(
            self.confirm_password_input.input.setFocus
        )

        self.confirm_password_input.returnPressed.connect(
            self.handle_registration
        )

        # Password requirements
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

        # Explicit keyboard navigation order
        self.setTabOrder(
            self.username_input,
            self.password_input.input,
        )

        self.setTabOrder(
            self.password_input.input,
            self.password_input.toggle_button,
        )

        self.setTabOrder(
            self.password_input.toggle_button,
            self.confirm_password_input.input,
        )

        self.setTabOrder(
            self.confirm_password_input.input,
            self.confirm_password_input.toggle_button,
        )

        self.setTabOrder(
            self.confirm_password_input.toggle_button,
            self.register_button,
        )

        self.setTabOrder(
            self.register_button,
            self.back_button,
        )

    def showEvent(self, event):
        """Set initial keyboard focus."""
        super().showEvent(event)
        self.username_input.setFocus()

    def keyPressEvent(self, event):
        """Support Escape navigation."""
        if event.key() == Qt.Key.Key_Escape:
            if not event.isAutoRepeat():
                self.back_to_login.emit()

            event.accept()
            return

        super().keyPressEvent(event)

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
