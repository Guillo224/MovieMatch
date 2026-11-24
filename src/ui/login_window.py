
from PyQt6.QtWidgets import (
    QWidget,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QMessageBox,
)
from PyQt6.QtCore import pyqtSignal, Qt

from src.services.auth_service import AuthService
from src.ui.password_field import PasswordField
from src.ui.keyboard_button import KeyboardButton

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
        self.username_input.setAccessibleName("Username")

        # Password with visibility toggle
        self.password_input = PasswordField(
            placeholder="Password"
        )

        # Login button
        self.login_button = KeyboardButton("Login")
        self.login_button.clicked.connect(
            self.handle_login
        )

        # Keyboard submission
        self.username_input.returnPressed.connect(
            self.handle_login
        )

        self.password_input.returnPressed.connect(
            self.handle_login
        )

        # Register button
        self.register_button = KeyboardButton("Create Account")
        self.register_button.clicked.connect(
            self.open_register.emit
        )

        # Main window layout
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(20, 20, 20, 20)

        # Centered form container
        form_container = QWidget()
        form_container.setMaximumWidth(460)

        # Form layout
        layout = QVBoxLayout(form_container)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(12)

        # Application heading
        title_label = QLabel("Welcome to MovieMatch")
        title_label.setStyleSheet(
            "font-size: 22px; font-weight: bold;"
        )

        subtitle_label = QLabel(
            "Discover movies you'll love."
        )

        # Login section
        login_label = QLabel("Sign in to your account")
        login_label.setStyleSheet(
            "font-size: 16px; font-weight: bold;"
        )

        layout.addWidget(title_label)
        layout.addWidget(subtitle_label)
        layout.addSpacing(20)

        layout.addWidget(login_label)
        layout.addWidget(self.username_input)
        layout.addWidget(self.password_input)
        layout.addWidget(self.login_button)

        # Registration section
        layout.addSpacing(20)

        register_label = QLabel("New to MovieMatch?")
        register_label.setStyleSheet(
            "font-size: 16px; font-weight: bold;"
        )

        register_description = QLabel(
            "Create an account to start rating movies "
            "and get personalized recommendations."
        )

        register_description.setWordWrap(True)

        self.register_button.setText("Create a Free Account")
        self.register_button.setMinimumHeight(42)

        self.register_button.setStyleSheet("""
            QPushButton {
                background-color: #2563EB;
                color: white;
                font-weight: bold;
                border-radius: 6px;
                padding: 10px;
            }

            QPushButton:hover {
                background-color: #1D4ED8;
            }

            QPushButton:focus {
                border: 2px solid #93C5FD;
            }
        """)

        layout.addWidget(register_label)
        layout.addWidget(register_description)
        layout.addWidget(self.register_button)

        # Center the form vertically and horizontally
        main_layout.addStretch(1)

        main_layout.addWidget(
            form_container,
            alignment=Qt.AlignmentFlag.AlignHCenter
        )

        main_layout.addStretch(1)

        self.setLayout(main_layout)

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
            self.login_button,
        )

        self.setTabOrder(
            self.login_button,
            self.register_button,
        )

    def showEvent(self, event):
        """Set initial keyboard focus when login is displayed."""
        super().showEvent(event)
        self.username_input.setFocus()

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
