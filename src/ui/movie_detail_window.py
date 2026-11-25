"""
movie_detail_window.py - Movie detail screen (FR-04, FR-07, issues #12 and #22) (Changes for issue #22)

Opens when the user picks a movie in the Catalog. It asks CatalogService
for the full Movie and shows it. Ratings and the watchlist go through
RatingService and WatchlistService, so the window never touches SQL.
"""

from pathlib import Path

from PyQt6.QtCore import Qt, QThread, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import QEvent

from PyQt6.QtWidgets import (
    QWidget,
    QLabel,
    QVBoxLayout,
    QHBoxLayout,
    QLayout,
    QMessageBox,
    QComboBox,
    QScrollArea,
)

from src.database.errors import DatabaseError, RecordNotFoundError
from src.models.movie import Movie
from src.ui.movie_card import MovieCard
from src.ui.keyboard_button import KeyboardButton
from src.ui.movie_list_navigator import MovieListNavigator
from src.services.catalog_service import CatalogService
from src.services.rating_service import RatingService
from src.services.watchlist_service import WatchlistService
from src.services.recommendation_service import RecommendationService

class HorizontalScrollArea(QScrollArea):
    """Use the mouse wheel to scroll the carousel horizontally."""

    def wheelEvent(self, event):
        scrollbar = self.horizontalScrollBar()

        delta = event.pixelDelta().y()

        if not delta:
            delta = event.angleDelta().y()

        if delta:
            scrollbar.setValue(scrollbar.value() - delta)
            event.accept()
        else:
            super().wheelEvent(event)

class _SimilarMoviesWorker(QThread):
    completed = pyqtSignal(int, object)
    failed = pyqtSignal(int, str)

    def __init__(self, service, movie_id, request_id):
        super().__init__()
        self._service = service
        self._movie_id = movie_id
        self._request_id = request_id

    def run(self):
        try:
            results = self._service.get_similar_movies(self._movie_id, n=6)
        except Exception as error:
            self.failed.emit(self._request_id, str(error))
        else:
            self.completed.emit(self._request_id, results)

class MovieDetailWindow(QWidget):
    def __init__(
        self,
        catalog_service: CatalogService,
        dataset_root: str | Path = ".",
        rating_service: RatingService | None = None,
        watchlist_service: WatchlistService | None = None,
        recommendation_service: RecommendationService | None = None,
    ):
        super().__init__()

        self._service = catalog_service
        self.dataset_root = Path(dataset_root)

        # Optional, so the window still works as a plain viewer (and the
        # older tests that only pass a CatalogService keep working).
        self._ratings = rating_service
        self._watchlist = watchlist_service
        self._recommendations = recommendation_service

        # main.py sets the user after login. The movie is set in show_movie.
        # Until both are known, the rating and watchlist controls stay off.
        self._user_id = None
        self._movie_id = None
        self._similar_request_id = 0
        self._similar_workers = set()

        self.setWindowTitle("MovieMatch - Movie details")
        self.setMinimumWidth(650)

        self._build_widgets()
        self._build_layout()
        self.similar_navigator = MovieListNavigator(
            self.similar_scroll_area, orientation="horizontal"
        )
        self.setTabOrder(self.rating_combo, self.rate_button)
        self.setTabOrder(self.rate_button, self.watchlist_button)
        self.setTabOrder(self.watchlist_button, self.rating_combo)
        self._refresh_user_controls()

    @staticmethod
    def _generate_rating_choices() -> list[float]:
        """Generate ratings from 0.5 to 5.0 in half-star increments."""
        return [step / 2 for step in range(1, 11)]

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

        self.rating_combo = QComboBox()
        self.rating_combo.setPlaceholderText("Choose")
        self.rating_combo.setAccessibleName("Your rating")
        self.rating_combo.setAccessibleDescription(
            "Choose a rating from 0.5 to 5.0 stars in half-star increments."
        )

        for value in self._generate_rating_choices():
            self.rating_combo.addItem(f"{value:.1f} ★", value)

        self.rate_button = KeyboardButton("Rate")
        self.rate_button.setAccessibleName("Rate movie")
        self.rate_button.setAccessibleDescription("Save your selected movie rating.")
        self.rate_button.clicked.connect(self._submit_rating)

        self.user_rating_label = QLabel()

        self.watchlist_button = KeyboardButton("Add to Watchlist")
        self.watchlist_button.setAccessibleName("Add to Watchlist")
        self.watchlist_button.setAccessibleDescription(
            "Add this movie to your watchlist."
        )
        self.watchlist_button.clicked.connect(self._toggle_watchlist)

        self._build_similar_widgets()

    def _build_similar_widgets(self):
        """Initialize the similar-movie status and horizontal scroll area."""
        self.similar_status_label = QLabel("Open a movie to see similar titles.")
        self.similar_status_label.setObjectName("similar_status_label")

        self.similar_container = QWidget()
        self.similar_layout = QHBoxLayout(self.similar_container)
        self.similar_layout.setSizeConstraint(
            QLayout.SizeConstraint.SetMinAndMaxSize
        )

        self.similar_scroll_area = HorizontalScrollArea()
        self.similar_scroll_area.setWidgetResizable(True)
        self.similar_scroll_area.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.similar_scroll_area.setWidget(self.similar_container)
        self.similar_scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )
        self.similar_scroll_area.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.similar_container.setMinimumHeight(190)
        self.similar_scroll_area.setMinimumHeight(210)
        self.similar_scroll_area.setMaximumHeight(240)

    def _build_layout(self):
        # Main vertical layout for the entire window.
        main_layout = QVBoxLayout()

        # Top section: poster on the left, details on the right.
        movie_layout = QHBoxLayout()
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

        movie_layout.addWidget(self.poster_label)
        movie_layout.addLayout(details_layout, 1)

        # Add the top section to the window.
        main_layout.addLayout(movie_layout)

        # Bottom section: full-width More Like This carousel.
        main_layout.addSpacing(16)
        self._build_similar_layout(main_layout)
        main_layout.addStretch()

        self.setLayout(main_layout)

    def _build_similar_layout(self, main_layout: QVBoxLayout):
        """Add the More Like This section to the movie-details layout."""
        main_layout.addWidget(QLabel("More Like This"))
        main_layout.addWidget(self.similar_status_label)
        main_layout.addWidget(self.similar_scroll_area)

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
        self._load_similar_movies(movie_id)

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

    def _clear_similar_movies(self):
        self.similar_navigator.clear()
        while self.similar_layout.count():
            item = self.similar_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def _load_similar_movies(self, movie_id):
        self._similar_request_id += 1
        request_id = self._similar_request_id
        self._clear_similar_movies()
        if self._recommendations is None:
            self.similar_status_label.setText("Similar movies are unavailable.")
            self.similar_scroll_area.hide()
            return
        self.similar_scroll_area.show()
        self.similar_status_label.setText("Loading similar movies...")
        worker = _SimilarMoviesWorker(
            self._recommendations, movie_id, request_id
        )
        self._similar_workers.add(worker)
        worker.completed.connect(self._show_similar_movies)
        worker.failed.connect(self._show_similar_error)
        worker.finished.connect(lambda w=worker: self._similar_worker_finished(w))
        worker.start()

    @pyqtSlot(int, object)
    def _show_similar_movies(self, request_id, results):
        if request_id != self._similar_request_id or self._movie_id is None:
            return
        self._clear_similar_movies()
        if not results:
            self.similar_status_label.setText("No similar movies found.")
            return
        self.similar_status_label.setText(f"{len(results)} similar movie(s).")

        for recommendation in results:
            card = MovieCard(recommendation.movie, self.dataset_root)

            card.installEventFilter(self)

            for child in card.findChildren(QWidget):
                child.installEventFilter(self)

            card.setFixedWidth(280)
            card.movie_selected.connect(self.show_movie)
            self.similar_layout.addWidget(card)
            self.similar_navigator.add_card(card)

        if self.similar_navigator.cards:
            self.setTabOrder(self.watchlist_button, self.similar_navigator.cards[0])
            for current, following in zip(
                self.similar_navigator.cards,
                self.similar_navigator.cards[1:],
            ):
                self.setTabOrder(current, following)
            self.setTabOrder(
                self.similar_navigator.cards[-1], self.rating_combo
            )

        self.similar_layout.addStretch()

    @pyqtSlot(int, str)
    def _show_similar_error(self, request_id, message):
        if request_id != self._similar_request_id or self._movie_id is None:
            return
        self._clear_similar_movies()
        self.similar_status_label.setText(f"Unable to load similar movies: {message}")

    def _similar_worker_finished(self, worker):
        self._similar_workers.discard(worker)
        worker.deleteLater()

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
            self.watchlist_button.setAccessibleName("Add to Watchlist")
            self.watchlist_button.setAccessibleDescription(
                "Add this movie to your watchlist."
            )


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
            self.watchlist_button.setAccessibleName("Remove from Watchlist")
            self.watchlist_button.setAccessibleDescription(
                "Remove this movie from your watchlist."
            )
        else:
            self.watchlist_button.setText("Add to Watchlist")
            self.watchlist_button.setAccessibleName("Add to Watchlist")
            self.watchlist_button.setAccessibleDescription(
                "Add this movie to your watchlist."
            )

    def _toggle_watchlist(self):
        try:
            self._watchlist.toggle(self._user_id, self._movie_id)
            # Ask the service again instead of guessing, so the button
            # always matches what is really saved.
            self._show_watchlist_state()
        except DatabaseError as error:
            QMessageBox.critical(self, "Could not update your watchlist", str(error))

    def closeEvent(self, event):
        self._similar_request_id += 1
        super().closeEvent(event)

    def showEvent(self, event):
        super().showEvent(event)
        self.rating_combo.setFocus()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close()
            event.accept()
            return
        super().keyPressEvent(event)

    def wait_for_workers(self):
        """Wait for active similar-movie requests to finish."""
        for worker in tuple(self._similar_workers):
            worker.wait()

    def eventFilter(self, watched, event):
        """Forward mouse-wheel events from movie cards to the carousel."""
        if event.type() == QEvent.Type.Wheel:
            self.similar_scroll_area.wheelEvent(event)
            return True

        return super().eventFilter(watched, event)
