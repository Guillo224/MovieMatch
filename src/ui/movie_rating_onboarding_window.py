
"""Movie rating screen for MovieMatch onboarding (FR-08)."""

from pathlib import Path

from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtWidgets import (
    QWidget,
    QLabel,
    QVBoxLayout,
    QHBoxLayout,
    QComboBox,
    QScrollArea,
    QFrame,
)

from src.models.movie import Movie
from src.services.rating_service import SUPPORTED_RATINGS
from src.ui.movie_card import MovieCard
from src.ui.keyboard_button import KeyboardButton
from src.ui.theme import PRIMARY

SAVED_AUTOMATICALLY = "Your ratings are saved automatically."
READY_TO_FINISH = "You can finish now or keep rating."


class MovieRatingOnboardingWindow(QWidget):
    ratings_submitted = pyqtSignal(dict)
    rating_removal_requested = pyqtSignal(int)
    rating_changed = pyqtSignal(int, float)
    browse_requested = pyqtSignal()
    back_requested = pyqtSignal()

    def __init__(
        self,
        movies: list[Movie],
        dataset_root: str | Path = ".",
    ):
        super().__init__()

        self.movies = movies
        self.rating_combos = {}
        self.dataset_root = Path(dataset_root)

        self.setWindowTitle("MovieMatch — Rate Movies")
        self.setProperty("page", True)
        self.setMinimumSize(760, 480)
        self.resize(1100, 750)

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

        step = QLabel("STEP 02 / 02")
        step.setObjectName("onboardingStep")

        header_layout.addWidget(brand)
        header_layout.addStretch(1)
        header_layout.addWidget(step)

        layout.addWidget(header)

        # Main content
        content = QWidget()
        content.setProperty("page", True)

        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(24, 20, 24, 20)
        content_layout.setSpacing(12)

        steps = QHBoxLayout()
        steps.setSpacing(6)

        for _ in range(2):
            step_indicator = QFrame()
            step_indicator.setObjectName("stepActive")
            step_indicator.setFixedHeight(3)
            steps.addWidget(step_indicator, 1)

        content_layout.addLayout(steps)
        content_layout.addSpacing(6)

        eyebrow = QLabel("FINE-TUNE YOUR MATCHES")
        eyebrow.setObjectName("onboardingEyebrow")

        title = QLabel("Rate movies you've watched.")
        title.setObjectName("onboardingHeading")
        title.setWordWrap(True)

        description = QLabel(
            "Rate at least five different movies to "
            "personalize your recommendations."
        )
        description.setProperty("role", "muted")
        description.setWordWrap(True)

        content_layout.addWidget(eyebrow)
        content_layout.addWidget(title)
        content_layout.addWidget(description)

        # Rating progress panel
        progress_panel = QFrame()
        progress_panel.setObjectName("onboardingRatingPanel")

        progress_layout = QVBoxLayout(progress_panel)
        progress_layout.setContentsMargins(16, 12, 16, 12)
        progress_layout.setSpacing(6)

        progress_heading = QLabel("Your progress")
        progress_heading.setProperty("role", "section")

        self.progress_label = QLabel("Movies rated: 0 / 5")
        self.progress_label.setObjectName(
            "onboardingProgress"
        )

        progress_row = QHBoxLayout()
        progress_row.addWidget(progress_heading)
        progress_row.addStretch(1)
        progress_row.addWidget(self.progress_label)

        progress_layout.addLayout(progress_row)

        self.progress_description = QLabel(SAVED_AUTOMATICALLY)
        self.progress_description.setProperty("role", "muted")
        self.progress_description.setWordWrap(True)

        progress_layout.addWidget(self.progress_description)

        content_layout.addWidget(progress_panel)

        # Movie collection
        collection_heading = QLabel("Movies to rate")
        collection_heading.setProperty("role", "section")

        content_layout.addWidget(collection_heading)

        self.movie_scroll_area = QScrollArea()
        self.movie_scroll_area.setWidgetResizable(True)
        self.movie_scroll_area.setFocusPolicy(
            Qt.FocusPolicy.NoFocus
        )
        self.movie_scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        content_layout.addWidget(self.movie_scroll_area, 1)
        layout.addWidget(content, 1)

        # Persistent navigation footer
        footer = QFrame()
        footer.setProperty("role", "panel")

        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(24, 14, 24, 14)
        footer_layout.setSpacing(12)

        self.back_button = KeyboardButton("Back to Genres")
        self.back_button.setMinimumHeight(44)

        self.browse_button = KeyboardButton(
            "Browse Catalog / Finish Later"
        )
        self.browse_button.setMinimumHeight(44)

        self.continue_button = KeyboardButton("Finish")
        self.continue_button.setProperty("role", "primary")
        self.continue_button.setMinimumHeight(44)
        self.continue_button.setMinimumWidth(140)
        self.continue_button.setEnabled(False)

        footer_layout.addWidget(self.back_button)
        footer_layout.addWidget(self.browse_button)
        footer_layout.addStretch(1)
        footer_layout.addWidget(self.continue_button)

        layout.addWidget(footer)

        self.back_button.clicked.connect(
            self.back_requested.emit
        )

        self.browse_button.clicked.connect(
            self.browse_requested.emit
        )

        self.continue_button.clicked.connect(
            self._submit_ratings
        )

        # Populate after all navigation widgets exist.
        self.set_movies(self.movies)

    def set_movies(self, movies: list[Movie]):
        """Refresh movie cards using the provided movie list."""

        self.movies = movies
        self.rating_combos = {}

        movie_container = QWidget()

        movie_layout = QVBoxLayout(movie_container)
        movie_layout.setContentsMargins(0, 0, 6, 0)
        movie_layout.setSpacing(10)

        focus_widgets = []

        if not self.movies:
            empty_label = QLabel(
                "No movies are available to rate right now."
            )
            empty_label.setProperty("role", "muted")
            empty_label.setWordWrap(True)
            movie_layout.addWidget(empty_label)

        for movie in self.movies:
            row = QHBoxLayout()
            row.setSpacing(12)

            movie_card = MovieCard(
                movie,
                dataset_root=self.dataset_root,
            )

            # Rating controls
            rating_panel = QFrame()
            rating_panel.setObjectName(
                "onboardingRatingPanel"
            )
            rating_panel.setFixedWidth(180)

            rating_layout = QVBoxLayout(rating_panel)
            rating_layout.setContentsMargins(12, 12, 12, 12)
            rating_layout.setSpacing(8)

            rating_label = QLabel("Your rating:")
            rating_label.setProperty("role", "muted")

            rating_combo = QComboBox()
            rating_combo.setMinimumHeight(40)
            rating_combo.setAccessibleName(
                f"Your rating for {movie.title}"
            )
            rating_combo.setAccessibleDescription(
                "Choose a rating from 0.5 to 5.0 stars "
                "in half-star increments."
            )

            rating_label.setBuddy(rating_combo)

            rating_combo.setPlaceholderText("Choose rating")
            rating_combo.setCurrentIndex(-1)

            for rating in SUPPORTED_RATINGS:
                rating_combo.addItem(
                    f"{rating:.1f} ★",
                    rating,
                )

            rating_combo.currentIndexChanged.connect(
                lambda index,
                movie_id=movie.movie_id,
                combo=rating_combo:
                    self._rating_selection_changed(
                        movie_id, combo
                    )
            )

            self.rating_combos[movie.movie_id] = rating_combo

            remove_button = KeyboardButton("Remove Rating")
            remove_button.setMinimumHeight(40)
            remove_button.setAccessibleName(
                f"Remove rating for {movie.title}"
            )

            remove_button.clicked.connect(
                lambda checked=False,
                movie_id=movie.movie_id:
                    self.rating_removal_requested.emit(movie_id)
            )

            rating_layout.addStretch(1)
            rating_layout.addWidget(rating_label)
            rating_layout.addWidget(rating_combo)
            rating_layout.addWidget(remove_button)
            rating_layout.addStretch(1)

            row.addWidget(movie_card, 1)
            row.addWidget(rating_panel)

            movie_layout.addLayout(row)

            focus_widgets.extend([
                movie_card,
                rating_combo,
                remove_button,
            ])

        movie_layout.addStretch(1)

        self.movie_scroll_area.setWidget(movie_container)
        self.movie_scroll_area.verticalScrollBar().setValue(0)

        # Explicit keyboard navigation
        focus_widgets.extend([
            self.back_button,
            self.browse_button,
            self.continue_button,
        ])

        for current, following in zip(
            focus_widgets, focus_widgets[1:]
        ):
            self.setTabOrder(current, following)

        if focus_widgets:
            self.setTabOrder(
                focus_widgets[-1], focus_widgets[0]
            )

    def set_progress(self, count: int, required: int):
        """Show the rating progress and say when Finish is available."""
        self.progress_label.setText(
            f"Movies rated: {min(count, required)} / {required}"
        )

        if count >= required:
            self.progress_description.setText(
                f"{READY_TO_FINISH} {SAVED_AUTOMATICALLY}"
            )
        else:
            self.progress_description.setText(SAVED_AUTOMATICALLY)

    def _rating_selection_changed(self, movie_id, combo):
        """Notify the application when a user selects a rating."""

        rating = combo.currentData()

        if rating is not None:
            self.rating_changed.emit(
                movie_id,
                float(rating),
            )

    def get_selected_ratings(self) -> dict[int, float]:
        """Return movie IDs and their selected ratings."""

        return {
            movie_id: combo.currentData()
            for movie_id, combo in self.rating_combos.items()
            if combo.currentData() is not None
        }

    def _submit_ratings(self):
        """Emit selected ratings for the application to save."""

        self.ratings_submitted.emit(
            self.get_selected_ratings()
        )

    def clear_movie_rating(self, movie_id: int):
        """Clear a rating without emitting a rating-change signal."""

        combo = self.rating_combos.get(movie_id)

        if combo is not None:
            combo.blockSignals(True)

            try:
                combo.setCurrentIndex(-1)
            finally:
                combo.blockSignals(False)

    def set_saved_ratings(self, ratings: dict[int, float]):
        """Restore saved ratings without triggering rating changes."""

        for movie_id, combo in self.rating_combos.items():
            saved_rating = ratings.get(movie_id)

            combo.blockSignals(True)

            try:
                if saved_rating is None:
                    combo.setCurrentIndex(-1)
                else:
                    combo.setCurrentIndex(
                        combo.findData(saved_rating)
                    )
            finally:
                combo.blockSignals(False)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.browse_requested.emit()
            event.accept()
            return

        super().keyPressEvent(event)

    def showEvent(self, event):
        super().showEvent(event)

        cards = self.movie_scroll_area.findChildren(MovieCard)

        if cards:
            cards[0].setFocus()
        else:
            self.browse_button.setFocus()
