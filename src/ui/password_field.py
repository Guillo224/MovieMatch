
from PyQt6.QtWidgets import (
    QWidget,
    QLineEdit,
    QPushButton,
    QHBoxLayout,
    QSizePolicy
)

from PyQt6.QtCore import pyqtSignal
from src.ui.keyboard_button import KeyboardButton

class PasswordField(QWidget):
    """Reusable password input with a visibility toggle."""

    returnPressed = pyqtSignal()
    def __init__(self, placeholder="Enter password", parent=None):
        super().__init__(parent)

        self.setMinimumHeight(44)

        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )

        # Password input
        self.input = QLineEdit()
        self.input.setPlaceholderText(placeholder)
        self.input.setEchoMode(QLineEdit.EchoMode.Password)
        self.input.setAccessibleName(placeholder)

        self.input.setFixedHeight(44)

        self.input.returnPressed.connect(
            self.returnPressed.emit
        )

        # Password visibility button
        self.toggle_button = KeyboardButton("Show")
        self.toggle_button.setCheckable(True)
        self.toggle_button.setFixedWidth(76)
        self.toggle_button.setFixedHeight(44)
        self.input.setMinimumHeight(40)
        self.toggle_button.setAccessibleName(
            "Show password"
        )

        self.toggle_button.toggled.connect(
            self.toggle_password_visibility
        )

        # Layout
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        layout.addWidget(self.input, 1)
        layout.addWidget(self.toggle_button)

        self.setFocusProxy(self.input)

        self.setTabOrder(
            self.input,
            self.toggle_button,
        )

    def toggle_password_visibility(self, visible: bool):
        """Update password visibility and toggle button state."""
        echo_mode = (
            QLineEdit.EchoMode.Normal
            if visible
            else QLineEdit.EchoMode.Password
        )

        action = "Hide" if visible else "Show"

        self.input.setEchoMode(echo_mode)
        self.toggle_button.setText(action)
        self.toggle_button.setAccessibleName(f"{action} password")

    def text(self):
        """Return the entered password."""
        return self.input.text()

    def clear(self):
        """Clear the password and restore hidden mode."""
        self.input.clear()
        self.reset_visibility()

    def setText(self, text):
        """Set the password input text."""
        self.input.setText(text)

    def setPlaceholderText(self, text):
        """Set the input placeholder."""
        self.input.setPlaceholderText(text)

    def reset_visibility(self):
        """Restore hidden password mode."""
        self.toggle_button.setChecked(False)
        self.toggle_password_visibility(False)

    def hideEvent(self, event):
        """Clear sensitive input whenever the widget is hidden."""
        self.clear()
        super().hideEvent(event)