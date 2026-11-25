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
)
from src.ui.keyboard_button import KeyboardButton

from src.models.movie import Movie
from src.services.rating_service import SUPPORTED_RATINGS
from src.ui.movie_card import MovieCard

class MovieRatingOnboardingWindow(QWidget):
    ratings_submitted = pyqtSignal(dict)
    rating_removal_requested = pyqtSignal(int)
    # FR-08: Notify the application whenever a movie is rated.
    rating_changed = pyqtSignal(int, float)
    # FR-08: Allow users to browse the catalog
    browse_requested = pyqtSignal()

    def __init__(
        self,
        movies: list[Movie],
        dataset_root: str | Path = ".",
    ):
        super().__init__()

        self.movies = movies
        self.rating_combos = {}

        # Store the dataset location before building the UI.
        self.dataset_root = Path(dataset_root)

        self.setWindowTitle("MovieMatch - Rate Movies")
        self.resize(950, 650)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)

        title = QLabel("Rate Movies")
        title.setStyleSheet(
            "font-size: 22px; font-weight: bold;"
        )

        description = QLabel(
            "Rate at least five different movies to personalize "
            "your recommendations."
        )
        description.setWordWrap(True)

        self.progress_label = QLabel("Movies rated: 0 / 5")

        layout.addWidget(title)
        layout.addWidget(description)
        layout.addWidget(self.progress_label)

        # FR-08: Keep the scroll area available so its movie cards
        # can be updated when the user's favorite genres change.
        self.movie_scroll_area = QScrollArea()
        self.movie_scroll_area.setWidgetResizable(True)
        self.movie_scroll_area.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        layout.addWidget(self.movie_scroll_area)

        # Populate the scroll area with the initial movie list.
        self.set_movies(self.movies)

        # FR-08 (Issue #13): Users cannot finish onboarding
        # until their genre and rating requirements are satisfied.
        self.continue_button = KeyboardButton("Finish")
        self.continue_button.setEnabled(False)

        # FR-08 (Issue #13): Users may leave onboarding
        # without satisfying the completion requirements.
        self.browse_button = KeyboardButton("Browse Catalog / Finish Later")
        layout.addWidget(self.browse_button)

        self.browse_button.clicked.connect(
            self.browse_requested.emit
        )

        layout.addWidget(self.continue_button)
        self.setTabOrder(self.movie_scroll_area, self.browse_button)
        self.setTabOrder(self.browse_button, self.continue_button)

        self.continue_button.clicked.connect(
            self._submit_ratings
        )

    def set_movies(self, movies: list[Movie]):
        """Refresh the movie cards using the provided movie list."""

        # FR-08 (Issue #13): Rebuild the movie cards when the
        # user's selected favorite genres change.
        self.movies = movies
        self.rating_combos = {}

        movie_container = QWidget()
        movie_layout = QVBoxLayout(movie_container)

        for movie in self.movies:
            row = QHBoxLayout()

            # Reuse the existing catalog movie card.
            movie_card = MovieCard(
                movie,
                dataset_root=self.dataset_root,
            )

            # Rating selector for this movie.
            rating_combo = QComboBox()
            rating_combo.setAccessibleName(f"Your rating for {movie.title}")
            rating_combo.setAccessibleDescription(
                "Choose a rating from 0.5 to 5.0 stars in half-star increments."
            )
            rating_combo.setPlaceholderText("Choose rating")
            rating_combo.setCurrentIndex(-1)

            for rating in SUPPORTED_RATINGS:
                rating_combo.addItem(
                    f"{rating:.1f} ★",
                    rating,
                )

            # FR-08: Emit the selected movie ID and rating immediately
            # instead of waiting for the user to click Continue.
            rating_combo.currentIndexChanged.connect(
                lambda index, movie_id=movie.movie_id, combo=rating_combo:
                    self._rating_selection_changed(movie_id, combo)
            )

            self.rating_combos[movie.movie_id] = rating_combo

            rating_layout = QVBoxLayout()
            rating_layout.addWidget(QLabel("Your rating:"))
            rating_layout.addWidget(rating_combo)

            remove_button = KeyboardButton("Remove Rating")
            remove_button.setAccessibleName(f"Remove rating for {movie.title}")

            remove_button.clicked.connect(
                lambda checked=False, movie_id=movie.movie_id:
                    self.rating_removal_requested.emit(movie_id)
            )

            rating_layout.addWidget(remove_button)
            rating_layout.addStretch()

            row.addWidget(movie_card, 1)
            row.addLayout(rating_layout)

            movie_layout.addLayout(row)

        movie_layout.addStretch()

        # Replace the old movie cards with the updated list.
        self.movie_scroll_area.setWidget(movie_container)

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
        """Clear a movie rating without emitting a rating-change signal."""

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

            # FR-08: Restoring a saved selection must not
            # trigger another database write.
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
