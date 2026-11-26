
from PyQt6.QtWidgets import (
    QWidget,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QHBoxLayout,
    QMessageBox,
    QSizePolicy,
    QScrollArea,
)
from PyQt6.QtCore import pyqtSignal, Qt

from src.services.auth_service import AuthService
from src.ui.auth_brand_panel import AuthBrandPanel
from src.ui.password_field import PasswordField
from src.ui.keyboard_button import KeyboardButton


class LoginWindow(QWidget):
    open_register = pyqtSignal()
    login_successful = pyqtSignal(object)

    def __init__(self, auth_service: AuthService):
        super().__init__()

        self.auth_service = auth_service

        self.setWindowTitle("MovieMatch — Sign In")
        self.setProperty("page", True)
        self.setMinimumSize(760, 480)

        # Username
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Username")
        self.username_input.setAccessibleName("Username")
        self.username_input.setMinimumHeight(44)

        # Password
        self.password_input = PasswordField(
            placeholder="Password"
        )

        # Login button
        self.login_button = KeyboardButton("Sign In")
        self.login_button.setProperty("role", "primary")
        self.login_button.setMinimumHeight(44)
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

        # Registration button
        self.register_button = KeyboardButton(
            "Create a Free Account"
        )
        self.register_button.setMinimumHeight(44)
        self.register_button.clicked.connect(
            self.open_register.emit
        )

        # Split-screen layout
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Left side: branding
        brand_panel = AuthBrandPanel()

        # Right side: authentication
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFocusPolicy(
            Qt.FocusPolicy.NoFocus
        )
        scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        auth_area = QWidget()

        auth_layout = QVBoxLayout(auth_area)
        auth_layout.setContentsMargins(32, 32, 32, 32)
        auth_layout.setSpacing(0)

        # Centered form
        form = QWidget()
        form.setMaximumWidth(400)

        form.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Preferred,
        )

        form_layout = QVBoxLayout(form)
        form_layout.setContentsMargins(0, 0, 0, 0)
        form_layout.setSpacing(12)

        # Heading
        title = QLabel("Welcome back.")
        title.setObjectName("authTitle")

        subtitle = QLabel("Sign in to your account.")
        subtitle.setProperty("role", "muted")
        subtitle.setWordWrap(True)

        form_layout.addWidget(title)
        form_layout.addWidget(subtitle)
        form_layout.addSpacing(24)

        # Username section
        username_label = QLabel("Username")
        username_label.setObjectName("authFieldLabel")
        username_label.setBuddy(self.username_input)

        form_layout.addWidget(username_label)
        form_layout.addWidget(self.username_input)
        form_layout.addSpacing(8)

        # Password section
        password_label = QLabel("Password")
        password_label.setObjectName("authFieldLabel")
        password_label.setBuddy(
            self.password_input.input
        )

        form_layout.addWidget(password_label)
        form_layout.addWidget(self.password_input)
        form_layout.addSpacing(12)

        form_layout.addWidget(self.login_button)

        # Registration section
        form_layout.addSpacing(24)

        register_label = QLabel("New to MovieMatch?")
        register_label.setProperty("role", "muted")
        register_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        form_layout.addWidget(register_label)
        form_layout.addWidget(self.register_button)

        # Center the form vertically and horizontally
        auth_layout.addStretch(1)

        auth_layout.addWidget(
            form,
            alignment=Qt.AlignmentFlag.AlignHCenter,
        )

        auth_layout.addStretch(1)

        scroll_area.setWidget(auth_area)

        # Approximately 55/45 split
        main_layout.addWidget(brand_panel, 11)
        main_layout.addWidget(scroll_area, 9)

        # Preserve explicit keyboard navigation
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
        """Set initial keyboard focus."""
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
