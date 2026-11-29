
"""Favorite-genre selection screen for MovieMatch (FR-08)."""

from PyQt6.QtCore import pyqtSignal, Qt, QEvent
from PyQt6.QtWidgets import (
    QWidget,
    QLabel,
    QVBoxLayout,
    QGridLayout,
    QHBoxLayout,
    QCheckBox,
    QMessageBox,
    QFrame,
    QScrollArea,
)

from src.ui.keyboard_button import KeyboardButton
from src.ui.theme import PRIMARY


class OnboardingWindow(QWidget):
    genres_selected = pyqtSignal(list)
    browse_requested = pyqtSignal()

    def __init__(self, available_genres: list[str]):
        super().__init__()

        # The caller passes CatalogService.get_genres(), which already
        # hides excluded genres such as IMAX.
        self.available_genres = sorted({
            genre for genre in available_genres if genre
        })
        self.genre_checkboxes = {}

        self.setWindowTitle("MovieMatch — Discover Your Taste")
        self.setProperty("page", True)
        self.setMinimumSize(760, 480)
        self.resize(1000, 700)

        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Branded header
        header = QFrame()
        header.setObjectName("catalogHeader")

        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(24, 14, 24, 14)

        brand = QLabel(
            f'Movie<span style="color: {PRIMARY};">Match</span>'
        )
        brand.setObjectName("catalogBrand")

        step = QLabel("STEP 01 / 02")
        step.setObjectName("onboardingStep")

        header_layout.addWidget(brand)
        header_layout.addStretch(1)
        header_layout.addWidget(step)

        layout.addWidget(header)

        # Scrollable content
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        content = QWidget()
        content.setProperty("page", True)

        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(24, 24, 24, 24)
        content_layout.setSpacing(12)

        # Step indicator
        steps = QHBoxLayout()
        steps.setSpacing(6)

        step_one = QFrame()
        step_one.setObjectName("stepActive")
        step_one.setFixedHeight(3)

        step_two = QFrame()
        step_two.setObjectName("stepInactive")
        step_two.setFixedHeight(3)

        steps.addWidget(step_one, 1)
        steps.addWidget(step_two, 1)

        content_layout.addLayout(steps)
        content_layout.addSpacing(12)

        eyebrow = QLabel("MAKE IT YOURS")
        eyebrow.setObjectName("onboardingEyebrow")

        title = QLabel("What's your movie taste?")
        title.setObjectName("onboardingHeading")
        title.setWordWrap(True)

        description = QLabel(
            "Choose at least one favorite genre to help us "
            "find movies you'll love."
        )
        description.setProperty("role", "muted")
        description.setWordWrap(True)

        content_layout.addWidget(eyebrow)
        content_layout.addWidget(title)
        content_layout.addWidget(description)
        content_layout.addSpacing(12)

        # Genre selection tiles
        genre_layout = QGridLayout()
        genre_layout.setHorizontalSpacing(10)
        genre_layout.setVerticalSpacing(10)

        for column in range(3):
            genre_layout.setColumnStretch(column, 1)

        for index, genre in enumerate(self.available_genres):
            checkbox = QCheckBox(genre)
            checkbox.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            checkbox.installEventFilter(self)
            checkbox.setObjectName("genreTile")
            checkbox.setMinimumHeight(52)
            checkbox.setCursor(
                Qt.CursorShape.PointingHandCursor
            )
            checkbox.setAccessibleName(
                f"Favorite genre: {genre}"
            )

            self.genre_checkboxes[genre] = checkbox

            genre_layout.addWidget(
                checkbox,
                index // 3,
                index % 3,
            )

        content_layout.addLayout(genre_layout)

        self.selection_label = QLabel("0 genre(s) selected")
        self.selection_label.setObjectName(
            "onboardingProgress"
        )

        content_layout.addSpacing(8)
        content_layout.addWidget(self.selection_label)
        content_layout.addStretch(1)

        for checkbox in self.genre_checkboxes.values():
            checkbox.toggled.connect(
                self._update_selection_count
            )

        self.scroll_area.setWidget(content)
        layout.addWidget(self.scroll_area, 1)

        # Persistent navigation footer
        footer = QFrame()
        footer.setProperty("role", "panel")

        button_layout = QHBoxLayout(footer)
        button_layout.setContentsMargins(24, 14, 24, 14)
        button_layout.setSpacing(12)

        self.browse_button = KeyboardButton("Browse Catalog")
        self.browse_button.setMinimumHeight(44)

        self.continue_button = KeyboardButton("Continue")
        self.continue_button.setProperty("role", "primary")
        self.continue_button.setMinimumHeight(44)
        self.continue_button.setMinimumWidth(140)

        button_layout.addWidget(self.browse_button)
        button_layout.addStretch(1)
        button_layout.addWidget(self.continue_button)

        layout.addWidget(footer)

        # Preserve keyboard navigation
        checkboxes = list(self.genre_checkboxes.values())

        for current, following in zip(
            checkboxes, checkboxes[1:]
        ):
            self.setTabOrder(current, following)

        if checkboxes:
            self.setTabOrder(
                checkboxes[-1], self.browse_button
            )

        self.setTabOrder(
            self.browse_button, self.continue_button
        )

        self.continue_button.clicked.connect(
            self._continue_onboarding
        )

        self.browse_button.clicked.connect(
            self.browse_requested.emit
        )

    def _update_selection_count(self):
        count = len(self.get_selected_genres())
        self.selection_label.setText(
            f"{count} genre(s) selected"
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

        self._update_selection_count()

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

        self._update_selection_count()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.browse_requested.emit()
            event.accept()
            return

        super().keyPressEvent(event)

    def eventFilter(self, watched, event):
        checkboxes = list(self.genre_checkboxes.values())

        if (
            watched in checkboxes
            and event.type() == QEvent.Type.KeyPress
        ):
            key = event.key()
            index = checkboxes.index(watched)

            if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                if not event.isAutoRepeat():
                    watched.click()
                return True

            offsets = {
                Qt.Key.Key_Left: -1,
                Qt.Key.Key_Right: 1,
                Qt.Key.Key_Up: -3,
                Qt.Key.Key_Down: 3,
            }

            if key in offsets:
                target = index + offsets[key]

                if 0 <= target < len(checkboxes):
                    checkboxes[target].setFocus()
                    self.scroll_area.ensureWidgetVisible(
                        checkboxes[target]
                    )

                return True
        return super().eventFilter(watched, event)

    def showEvent(self, event):
        super().showEvent(event)

        target = next(
            iter(self.genre_checkboxes.values()),
            self.browse_button,
        )

        target.setFocus()
