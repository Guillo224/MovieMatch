
from pathlib import Path

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QWidget,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QScrollArea,
)

from src.services.watchlist_service import WatchlistService
from src.ui.movie_card_utils import create_movie_card
from src.ui.layout_utils import clear_layout


class WatchlistWindow(QWidget):
    """Display all movies saved by the current user."""

    back_to_account = pyqtSignal()
    movie_selected = pyqtSignal(int)
    window_closed = pyqtSignal()

    def __init__(
        self,
        watchlist_service: WatchlistService,
        user_id: int,
        dataset_root: str | Path = ".",
    ):
        super().__init__()

        self.watchlist_service = watchlist_service
        self.user_id = user_id
        self.dataset_root = Path(dataset_root)

        self.setWindowTitle("MovieMatch - My Watchlist")
        self.setMinimumSize(700, 500)

        # Header
        self.title_label = QLabel("My Watchlist")
        self.title_label.setStyleSheet(
            "font-size: 22px; font-weight: bold;"
        )

        self.status_label = QLabel()
        self.status_label.setWordWrap(True)

        # Navigation
        self.back_button = QPushButton("Back to My Account")

        # Scrollable movie collection
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)

        self.movie_container = QWidget()
        self.movie_layout = QVBoxLayout(
            self.movie_container
        )

        self.scroll_area.setWidget(
            self.movie_container
        )

        # Main layout
        layout = QVBoxLayout(self)

        layout.addWidget(self.title_label)
        layout.addWidget(self.status_label)
        layout.addWidget(self.scroll_area)
        layout.addWidget(self.back_button)

        # Signals
        self.back_button.clicked.connect(
            self.back_to_account.emit
        )

    def clear_movies(self):
        """Remove previously displayed movie cards."""
        clear_layout(self.movie_layout)

    def refresh_watchlist(self):
        """Load and display all saved movies."""
        self.clear_movies()

        try:
            movies = self.watchlist_service.get_watchlist(
                self.user_id
            )

        except Exception as error:
            print(f"Watchlist loading error: {error}")
            self.status_label.setText(
                "Unable to load your watchlist."
            )
            self.scroll_area.hide()
            return

        if not movies:
            self.status_label.setText(
                "Your watchlist is empty. "
                "Browse the catalog to save movies!"
            )
            self.scroll_area.hide()
            return

        self.status_label.setText(
            f"You have {len(movies)} saved movie(s)."
        )

        self.scroll_area.show()

        for movie in movies:
            card = create_movie_card(
                movie,
                self.dataset_root,
                self.movie_selected.emit,
            )

            self.movie_layout.addWidget(card)

        self.movie_layout.addStretch()

    def closeEvent(self, event):
        """Notify the application when Full Watchlist closes."""
        self.window_closed.emit()
        super().closeEvent(event)