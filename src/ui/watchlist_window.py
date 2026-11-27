
from pathlib import Path

from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtWidgets import (
    QWidget,
    QLabel,
    QVBoxLayout,
    QHBoxLayout,
    QScrollArea,
    QFrame,
)

from src.services.watchlist_service import WatchlistService
from src.ui.movie_card_utils import create_movie_card
from src.ui.layout_utils import clear_layout
from src.ui.keyboard_button import KeyboardButton
from src.ui.movie_list_navigator import MovieListNavigator
from src.ui.theme import PRIMARY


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

        self.setWindowTitle("MovieMatch — My Watchlist")
        self.setProperty("page", True)
        self.setMinimumSize(760, 480)
        self.resize(1100, 750)

        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Branded navigation header
        header = QFrame()
        header.setObjectName("catalogHeader")

        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(24, 14, 24, 14)
        header_layout.setSpacing(12)

        brand = QLabel(
            f'Movie<span style="color: {PRIMARY};">Match</span>'
        )
        brand.setObjectName("catalogBrand")

        self.back_button = KeyboardButton(
            "Back to My Account"
        )
        self.back_button.setMinimumHeight(40)

        header_layout.addWidget(brand)
        header_layout.addStretch(1)
        header_layout.addWidget(self.back_button)

        layout.addWidget(header)

        # Main content
        content = QWidget()
        content.setProperty("page", True)

        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(24, 24, 24, 24)
        content_layout.setSpacing(12)

        eyebrow = QLabel("YOUR COLLECTION")
        eyebrow.setObjectName("accountEyebrow")

        self.title_label = QLabel("My Watchlist")
        self.title_label.setObjectName("accountHeading")

        description = QLabel(
            "All the stories you've saved for later."
        )
        description.setProperty("role", "muted")
        description.setWordWrap(True)

        content_layout.addWidget(eyebrow)
        content_layout.addWidget(self.title_label)
        content_layout.addWidget(description)
        content_layout.addSpacing(8)

        divider = QFrame()
        divider.setProperty("role", "divider")

        content_layout.addWidget(divider)
        content_layout.addSpacing(8)

        # Collection heading and status
        collection_header = QHBoxLayout()
        collection_header.setSpacing(12)

        collection_heading = QLabel("Saved movies")
        collection_heading.setProperty("role", "section")

        self.status_label = QLabel()
        self.status_label.setProperty("role", "muted")
        self.status_label.setWordWrap(True)

        collection_header.addWidget(collection_heading)
        collection_header.addStretch(1)
        collection_header.addWidget(self.status_label)

        content_layout.addLayout(collection_header)

        # Scrollable movie collection
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFocusPolicy(
            Qt.FocusPolicy.NoFocus
        )
        self.scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        self.movie_container = QWidget()

        self.movie_layout = QVBoxLayout(
            self.movie_container
        )
        self.movie_layout.setContentsMargins(0, 0, 6, 0)
        self.movie_layout.setSpacing(10)

        self.scroll_area.setWidget(self.movie_container)

        self.movie_navigator = MovieListNavigator(
            self.scroll_area,
            orientation="vertical",
        )

        content_layout.addWidget(self.scroll_area, 1)
        layout.addWidget(content, 1)

        # Signal connections
        self.back_button.clicked.connect(
            self.back_to_account.emit
        )

    def clear_movies(self):
        """Remove previously displayed movie cards."""
        self.movie_navigator.clear()
        clear_layout(self.movie_layout)

        self.scroll_area.verticalScrollBar().setValue(0)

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
            self.movie_navigator.add_card(card)

        if self.movie_navigator.cards:
            self.setTabOrder(
                self.back_button,
                self.movie_navigator.cards[0],
            )

            for current, following in zip(
                self.movie_navigator.cards,
                self.movie_navigator.cards[1:],
            ):
                self.setTabOrder(current, following)

            self.setTabOrder(
                self.movie_navigator.cards[-1],
                self.back_button,
            )

        self.movie_layout.addStretch()

    def closeEvent(self, event):
        """Notify the application when Full Watchlist closes."""
        self.window_closed.emit()
        super().closeEvent(event)

    def showEvent(self, event):
        super().showEvent(event)

        if self.movie_navigator.cards:
            self.movie_navigator.focus_card(0)
        else:
            self.back_button.setFocus()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.back_to_account.emit()
            self.close()
            event.accept()
            return

        super().keyPressEvent(event)
