
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from src.services.auth_service import (
    MAX_PASSWORD_BYTES,
    MIN_PASSWORD_LENGTH,
    PASSWORD_SYMBOLS,
    AuthService,
)
from src.ui.auth_brand_panel import AuthBrandPanel
from src.ui.keyboard_button import KeyboardButton
from src.ui.password_field import PasswordField


class RegisterWindow(QWidget):
    back_to_login = pyqtSignal()

    def __init__(self, auth_service: AuthService):
        super().__init__()

        self.auth_service = auth_service

        self.setWindowTitle("MovieMatch — Create Account")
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

        # Confirm password
        self.confirm_password_input = PasswordField(
            placeholder="Confirm Password"
        )

        # Register button
        self.register_button = KeyboardButton(
            "Create Account"
        )
        self.register_button.setProperty("role", "primary")
        self.register_button.setMinimumHeight(44)

        self.register_button.clicked.connect(
            self.handle_registration
        )

        # Back to login button
        self.back_button = KeyboardButton("Back to Login")
        self.back_button.setMinimumHeight(44)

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

        # Password requirements. AuthService enforces them; this hint
        # reads the same constants so the two never disagree.
        self.password_requirements = QLabel(
            "Password requirements:\n"
            f"• At least {MIN_PASSWORD_LENGTH} characters\n"
            f"• No more than {MAX_PASSWORD_BYTES} bytes (UTF-8)\n"
            "• Uppercase and lowercase letters\n"
            "• At least one digit (0-9)\n"
            f"• At least one symbol: {' '.join(PASSWORD_SYMBOLS)}\n"
            "• Different from your username"
        )

        self.password_requirements.setWordWrap(True)
        self.password_requirements.setProperty(
            "role", "metadata"
        )

        # Main split-screen layout
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Shared branding panel
        brand_panel = AuthBrandPanel()

        # Scrollable authentication area
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFocusPolicy(
            Qt.FocusPolicy.NoFocus
        )
        scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        auth_area = QWidget()
        auth_area.setProperty("page", True)

        auth_layout = QVBoxLayout(auth_area)
        auth_layout.setContentsMargins(32, 32, 32, 32)
        auth_layout.setSpacing(0)

        # Registration form
        form = QWidget()
        form.setMaximumWidth(400)
        form.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Preferred,
        )

        form_layout = QVBoxLayout(form)
        form_layout.setContentsMargins(0, 0, 0, 0)
        form_layout.setSpacing(12)

        # Form heading
        title = QLabel("Create an account.")
        title.setObjectName("authTitle")
        title.setWordWrap(True)

        subtitle = QLabel(
            "Find your next favorite movie."
        )
        subtitle.setProperty("role", "muted")
        subtitle.setWordWrap(True)

        form_layout.addWidget(title)
        form_layout.addWidget(subtitle)
        form_layout.addSpacing(20)

        # Username field
        username_label = QLabel("Username")
        username_label.setObjectName("authFieldLabel")
        username_label.setBuddy(self.username_input)

        form_layout.addWidget(username_label)
        form_layout.addWidget(self.username_input)
        form_layout.addSpacing(8)

        # Password field
        password_label = QLabel("Password")
        password_label.setObjectName("authFieldLabel")
        password_label.setBuddy(self.password_input.input)

        form_layout.addWidget(password_label)
        form_layout.addWidget(self.password_input)
        form_layout.addWidget(self.password_requirements)
        form_layout.addSpacing(8)

        # Confirm password field
        confirm_label = QLabel("Confirm password")
        confirm_label.setObjectName("authFieldLabel")
        confirm_label.setBuddy(
            self.confirm_password_input.input
        )

        form_layout.addWidget(confirm_label)
        form_layout.addWidget(
            self.confirm_password_input
        )
        form_layout.addSpacing(12)

        # Primary action
        form_layout.addWidget(self.register_button)
        form_layout.addSpacing(20)

        # Existing account navigation
        login_label = QLabel(
            "Already have an account?"
        )
        login_label.setProperty("role", "muted")
        login_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        form_layout.addWidget(login_label)
        form_layout.addWidget(self.back_button)

        # Center the form vertically and horizontally
        auth_layout.addStretch(1)
        auth_layout.addWidget(
            form,
            alignment=Qt.AlignmentFlag.AlignHCenter,
        )
        auth_layout.addStretch(1)

        scroll_area.setWidget(auth_area)

        # Same proportions as the login window
        main_layout.addWidget(brand_panel, 11)
        main_layout.addWidget(scroll_area, 9)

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
