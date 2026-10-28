"""Movie rating screen for MovieMatch onboarding (FR-08)."""
from pathlib import Path
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QWidget,
    QLabel,
    QVBoxLayout,
    QHBoxLayout,
    QComboBox,
    QPushButton,
    QScrollArea,
)

from src.models.movie import Movie
from src.services.rating_service import SUPPORTED_RATINGS
from src.ui.movie_card import MovieCard

class MovieRatingOnboardingWindow(QWidget):
    ratings_submitted = pyqtSignal(dict)
    rating_removal_requested = pyqtSignal(int)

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

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)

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
            rating_combo.setPlaceholderText("Choose rating")
            rating_combo.setCurrentIndex(-1)

            for rating in SUPPORTED_RATINGS:
                rating_combo.addItem(
                    f"{rating:.1f} ★",
                    rating,
                )

            self.rating_combos[movie.movie_id] = rating_combo

            rating_layout = QVBoxLayout()
            rating_layout.addWidget(QLabel("Your rating:"))
            rating_layout.addWidget(rating_combo)
            remove_button = QPushButton("Remove Rating")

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

        scroll_area.setWidget(movie_container)
        layout.addWidget(scroll_area)

        self.continue_button = QPushButton("Continue")
        layout.addWidget(self.continue_button)

        self.continue_button.clicked.connect(
            self._submit_ratings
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
        """Clear the selected rating for a movie."""

        combo = self.rating_combos.get(movie_id)

        if combo is not None:
            combo.setCurrentIndex(-1)

    def set_saved_ratings(self, ratings: dict[int, float]):
        """Restore saved ratings in the movie dropdowns."""

        for movie_id, combo in self.rating_combos.items():
            saved_rating = ratings.get(movie_id)

            if saved_rating is None:
                combo.setCurrentIndex(-1)
            else:
                combo.setCurrentIndex(
                    combo.findData(saved_rating)
            )