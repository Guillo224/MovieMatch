
"""Shared branding panel for authentication windows."""

from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QWidget,
    QLabel,
    QFrame,
    QVBoxLayout,
    QHBoxLayout,
)

from src.ui.theme import PRIMARY


LOGO_PATH = (
    Path(__file__).resolve().parents[2]
    / "assets"
    / "app_logo.jpg"
)


class AuthBrandPanel(QFrame):
    """Reusable MovieMatch authentication branding."""

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setObjectName("authBrandPanel")

        outer_layout = QHBoxLayout(self)
        outer_layout.setContentsMargins(40, 40, 40, 40)

        content = QWidget()
        content.setMaximumWidth(460)

        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        # Official application logo
        logo_label = QLabel()
        logo = QPixmap(str(LOGO_PATH))

        if not logo.isNull():
            logo_label.setPixmap(
                logo.scaled(
                    160,
                    160,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )

        # Brand name
        brand = QLabel(
            f'Movie<span style="color: {PRIMARY};">'
            'Match</span>'
        )
        brand.setObjectName("authBrandName")

        # Orange accent line
        accent = QFrame()
        accent.setObjectName("authAccent")
        accent.setFixedSize(48, 3)

        # Main headline
        headline = QLabel(
            "Great stories.\nBetter matches."
        )
        headline.setObjectName("authHeadline")
        headline.setWordWrap(True)

        # Supporting description
        description = QLabel(
            "Discover movies that match your taste, "
            "rate your favorites, and find something "
            "new to watch."
        )
        description.setProperty("role", "muted")
        description.setWordWrap(True)

        layout.addStretch(1)
        layout.addWidget(logo_label)
        layout.addWidget(brand)
        layout.addSpacing(12)
        layout.addWidget(accent)
        layout.addSpacing(12)
        layout.addWidget(headline)
        layout.addWidget(description)
        layout.addStretch(1)

        outer_layout.addStretch(1)
        outer_layout.addWidget(content, 1)
        outer_layout.addStretch(1)
