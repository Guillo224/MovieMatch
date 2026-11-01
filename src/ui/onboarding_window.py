
"""Favorite-genre selection screen for MovieMatch (FR-08)."""

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QWidget,
    QLabel,
    QVBoxLayout,
    QGridLayout,
    QHBoxLayout,
    QCheckBox,
    QPushButton,
    QMessageBox,
)


class OnboardingWindow(QWidget):
    genres_selected = pyqtSignal(list)
    browse_requested = pyqtSignal()

    def __init__(self, available_genres: list[str]):
        super().__init__()

        self.available_genres = sorted(
            set(available_genres)
        )
        self.genre_checkboxes = {}

        self.setWindowTitle("MovieMatch - Onboarding")
        self.resize(550, 450)

        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)

        title = QLabel("Welcome to MovieMatch!")
        title.setStyleSheet(
            "font-size: 22px; font-weight: bold;"
        )

        description = QLabel(
            "Let's personalize your movie experience.\n"
            "Select at least one of your favorite genres."
        )
        description.setWordWrap(True)

        layout.addWidget(title)
        layout.addWidget(description)

        genre_layout = QGridLayout()

        for index, genre in enumerate(self.available_genres):
            checkbox = QCheckBox(genre)
            self.genre_checkboxes[genre] = checkbox

            genre_layout.addWidget(
                checkbox,
                index // 3,
                index % 3,
            )

        layout.addLayout(genre_layout)
        layout.addStretch()

        button_layout = QHBoxLayout()

        self.browse_button = QPushButton("Browse Catalog")
        self.continue_button = QPushButton("Continue")

        button_layout.addWidget(self.browse_button)
        button_layout.addStretch()
        button_layout.addWidget(self.continue_button)

        layout.addLayout(button_layout)

        self.continue_button.clicked.connect(
            self._continue_onboarding
        )
        self.browse_button.clicked.connect(
            self.browse_requested.emit
        )

    def get_selected_genres(self) -> list[str]:
        return [
            genre
            for genre, checkbox in self.genre_checkboxes.items()
            if checkbox.isChecked()
        ]

    def reset_selection(self):
        """Clear all selected genres."""
        for checkbox in self.genre_checkboxes.values():
            checkbox.setChecked(False)

    def _continue_onboarding(self):
        selected = self.get_selected_genres()

        if not selected:
            QMessageBox.warning(
                self,
                "Genre Selection Required",
                "Please select at least one favorite genre.",
            )
            return

        self.genres_selected.emit(selected)

    def set_selected_genres(self, genres: list[str]):
        """Restore a user's previously saved favorite genres."""
        selected = set(genres)

        for genre, checkbox in self.genre_checkboxes.items():
            checkbox.setChecked(genre in selected)