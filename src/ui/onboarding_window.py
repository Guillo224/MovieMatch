
"""Favorite-genre selection screen for MovieMatch (FR-08)."""

from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtWidgets import (
    QWidget,
    QLabel,
    QVBoxLayout,
    QGridLayout,
    QHBoxLayout,
    QCheckBox,
    QMessageBox,
)
from src.ui.keyboard_button import KeyboardButton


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
            checkbox.setAccessibleName(f"Favorite genre: {genre}")
            self.genre_checkboxes[genre] = checkbox

            genre_layout.addWidget(
                checkbox,
                index // 3,
                index % 3,
            )

        layout.addLayout(genre_layout)
        layout.addStretch()

        button_layout = QHBoxLayout()

        self.browse_button = KeyboardButton("Browse Catalog")
        self.continue_button = KeyboardButton("Continue")

        button_layout.addWidget(self.browse_button)
        button_layout.addStretch()
        button_layout.addWidget(self.continue_button)

        layout.addLayout(button_layout)
        checkboxes = list(self.genre_checkboxes.values())
        for current, following in zip(checkboxes, checkboxes[1:]):
            self.setTabOrder(current, following)
        if checkboxes:
            self.setTabOrder(checkboxes[-1], self.browse_button)
        self.setTabOrder(self.browse_button, self.continue_button)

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

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.browse_requested.emit()
            event.accept()
            return
        super().keyPressEvent(event)

    def showEvent(self, event):
        super().showEvent(event)
        target = next(iter(self.genre_checkboxes.values()), self.browse_button)
        target.setFocus()
