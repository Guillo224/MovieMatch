"""
movie_detail_window.py - Movie detail screen (FR-04, FR-07, issues #12 and #22) (Changes for issue #22)

Opens when the user picks a movie in the Catalog. It asks CatalogService
for the full Movie and shows it. Ratings and the watchlist go through
RatingService and WatchlistService, so the window never touches SQL.
"""

from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QWidget,
    QLabel,
    QVBoxLayout,
    QHBoxLayout,
    QMessageBox,
    QComboBox,
    QPushButton,
)

from src.database.errors import DatabaseError, RecordNotFoundError
from src.models.movie import Movie
from src.services.catalog_service import CatalogService
from src.services.rating_service import RatingService
from src.services.watchlist_service import WatchlistService

# Half-star scale from 0.5 to 5.0 (revised FR-04).
RATING_CHOICES = [step / 2 for step in range(1, 11)]


class MovieDetailWindow(QWidget):
    def __init__(
        self,
        catalog_service: CatalogService,
        dataset_root: str | Path = ".",
        rating_service: RatingService | None = None,
        watchlist_service: WatchlistService | None = None,
    ):
        super().__init__()

        self._service = catalog_service
        self.dataset_root = Path(dataset_root)

        # Optional, so the window still works as a plain viewer (and the
        # older tests that only pass a CatalogService keep working).
        self._ratings = rating_service
        self._watchlist = watchlist_service

        # main.py sets the user after login. The movie is set in show_movie.
        # Until both are known, the rating and watchlist controls stay off.
        self._user_id = None
        self._movie_id = None

        self.setWindowTitle("MovieMatch - Movie details")
        self.setMinimumWidth(650)

        self._build_widgets()
        self._build_layout()
        self._refresh_user_controls()

    # ---------- building the window ----------

    def _build_widgets(self):
        self.title_label = QLabel()
        self.title_label.setStyleSheet("font-size: 18px; font-weight: bold;")
        self.title_label.setWordWrap(True)

        self.info_label = QLabel()

        self.genres_label = QLabel()
        self.genres_label.setWordWrap(True)

        self.cast_label = QLabel()
        self.cast_label.setWordWrap(True)

        self.synopsis_label = QLabel()
        self.synopsis_label.setWordWrap(True)

        self.poster_label = QLabel()
        self.poster_label.setFixedSize(200, 300)
        self.poster_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        # A combo box instead of a free number field, so the user can
        # only pick valid half-star values.
        self.rating_combo = QComboBox()
        self.rating_combo.setPlaceholderText("Choose")
        for value in RATING_CHOICES:
            self.rating_combo.addItem(f"{value:.1f} ★", value)

        self.rate_button = QPushButton("Rate")
        self.rate_button.clicked.connect(self._submit_rating)

        self.user_rating_label = QLabel()

        self.watchlist_button = QPushButton("Add to Watchlist")
        self.watchlist_button.clicked.connect(self._toggle_watchlist)

    def _build_layout(self):
        layout = QHBoxLayout()

        details_layout = QVBoxLayout()
        details_layout.addWidget(self.title_label)
        details_layout.addWidget(self.info_label)
        details_layout.addWidget(self.genres_label)
        details_layout.addWidget(self.cast_label)
        details_layout.addWidget(QLabel("Synopsis:"))
        details_layout.addWidget(self.synopsis_label)

        rating_row = QHBoxLayout()
        rating_row.addWidget(QLabel("Your rating:"))
        rating_row.addWidget(self.rating_combo)
        rating_row.addWidget(self.rate_button)
        rating_row.addStretch()

        details_layout.addLayout(rating_row)
        details_layout.addWidget(self.user_rating_label)
        details_layout.addWidget(self.watchlist_button)
        details_layout.addStretch()

        layout.addWidget(self.poster_label)
        layout.addLayout(details_layout, 1)

        self.setLayout(layout)

    def _load_poster(self, movie: Movie):
        self.poster_label.clear()

        poster_path = getattr(movie, "poster_path", None)

        if poster_path:
            full_path = Path(poster_path)

            if not full_path.is_absolute():
                full_path = self.dataset_root / full_path

            pixmap = QPixmap(str(full_path))

            if not pixmap.isNull():
                self.poster_label.setPixmap(
                    pixmap.scaled(
                        200,
                        300,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
                return

        self.poster_label.setText("No Poster")

    # ---------- session ----------

    def set_user(self, user_id: int | None):
        # main.py calls this with the id on login and with None on logout,
        # so a new session never sees the previous user's rating or list.
        self._user_id = user_id
        self._refresh_user_controls()

    # ---------- showing a movie ----------

    def show_movie(self, movie_id: int):
        # Connected to CatalogWindow.movie_selected. It gets only the id
        # and asks the service for the full, up-to-date Movie.
        try:
            movie = self._service.get_movie_details(movie_id)
        # RecordNotFoundError is also a DatabaseError, so it has to come
        # first or the general except below would catch it.
        except RecordNotFoundError as error:
            QMessageBox.warning(self, "Movie not found", str(error))
            return
        except DatabaseError as error:
            QMessageBox.critical(self, "Could not load the movie", str(error))
            return

        self._movie_id = movie_id
        self._fill(movie)
        self._refresh_user_controls()

        self.show()
        # Bring the window to the front if it was already open.
        self.raise_()
        self.activateWindow()

    def _fill(self, movie: Movie):
        self.setWindowTitle(f"MovieMatch - {movie.title}")
        self.title_label.setText(movie.title)
        self.info_label.setText(self._format_info(movie))
        # join() on an empty list gives "", so "or" picks the fallback text.
        self.genres_label.setText("Genres: " + (", ".join(movie.genres) or "Not available"))
        self.cast_label.setText("Cast: " + (", ".join(movie.cast_names) or "Not available"))
        self.synopsis_label.setText(movie.synopsis or "No synopsis available.")
        self._load_poster(movie)

    @staticmethod
    def _format_info(movie):
        # Example: "1995  ·  ★ 3.9 (1,000 ratings)"
        parts = []
        if movie.release_year:
            parts.append(str(movie.release_year))
        if movie.avg_rating is not None:
            parts.append(f"★ {movie.avg_rating:.1f} ({movie.rating_count:,} ratings)")
        return "  ·  ".join(parts)

    # ---------- rating and watchlist ----------
    # Refactored refresh_user_controls into two methods

    def _refresh_user_controls(self):
        # Determine whether the controls can be used.
        ready = self._user_id is not None and self._movie_id is not None
        can_rate = ready and self._ratings is not None
        can_use_watchlist = ready and self._watchlist is not None

        self._configure_user_controls(can_rate, can_use_watchlist)

        try:
            if can_rate:
                self._show_current_rating()
            if can_use_watchlist:
                self._show_watchlist_state()
        except DatabaseError as error:
            QMessageBox.critical(self, "Could not load your data", str(error))


    def _configure_user_controls(
        self, can_rate: bool, can_use_watchlist: bool
    ) -> None:
        self.rating_combo.setEnabled(can_rate)
        self.rate_button.setEnabled(can_rate)
        self.watchlist_button.setEnabled(can_use_watchlist)

        if not can_rate:
            self.rating_combo.setCurrentIndex(-1)
            self.user_rating_label.setText("Log in to rate this movie.")

        if not can_use_watchlist:
            self.watchlist_button.setText("Add to Watchlist")


    def _show_current_rating(self):
        rating = self._ratings.get_rating(self._user_id, self._movie_id)

        if rating is None:
            # Empty combo, so the last movie's rating doesn't carry over.
            self.rating_combo.setCurrentIndex(-1)
            self.user_rating_label.setText("You haven't rated this movie yet.")
        else:
            self.rating_combo.setCurrentIndex(self.rating_combo.findData(rating.rating))
            self.user_rating_label.setText(f"Your rating: {rating.rating:.1f} ★")

    def _submit_rating(self):
        value = self.rating_combo.currentData()
        if value is None:
            QMessageBox.warning(self, "No rating selected", "Choose a rating from 0.5 to 5.0 first.")
            return

        try:
            # Rating the same movie again replaces the old rating.
            self._ratings.rate_movie(self._user_id, self._movie_id, value)
        except (ValueError, DatabaseError) as error:
            QMessageBox.critical(self, "Could not save your rating", str(error))
            return

        self._show_current_rating()

    def _show_watchlist_state(self):
        if self._watchlist.is_in_watchlist(self._user_id, self._movie_id):
            self.watchlist_button.setText("Remove from Watchlist")
        else:
            self.watchlist_button.setText("Add to Watchlist")

    def _toggle_watchlist(self):
        try:
            self._watchlist.toggle(self._user_id, self._movie_id)
            # Ask the service again instead of guessing, so the button
            # always matches what is really saved.
            self._show_watchlist_state()
        except DatabaseError as error:
            QMessageBox.critical(self, "Could not update your watchlist", str(error))