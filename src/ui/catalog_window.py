
from pathlib import Path

from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtGui import QShortcut, QKeySequence

from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLineEdit,
    QComboBox,
    QLabel,
    QScrollArea,
    QMessageBox,
    QFrame,
)

from src.services.catalog_service import CatalogService, PAGE_SIZE
from src.ui.movie_card_utils import create_movie_card
from src.ui.keyboard_button import KeyboardButton
from src.ui.movie_list_navigator import MovieListNavigator
from src.ui.theme import PRIMARY
from src.ui.layout_utils import clear_layout

class CatalogWindow(QWidget):
    open_account = pyqtSignal()
    open_recommendations = pyqtSignal()
    resume_onboarding = pyqtSignal()
    movie_selected = pyqtSignal(int)
    exit_requested = pyqtSignal()


    def __init__(
        self,
        catalog_service: CatalogService,
        dataset_root: str | Path = ".",
    ):
        super().__init__()

        # Service layer
        self.catalog_service = catalog_service
        self.dataset_root = Path(dataset_root)

        # Pagination
        self.page_size = PAGE_SIZE
        self.current_page = 0

        self.setWindowTitle("MovieMatch — Movie Catalog")
        self.setProperty("page", True)
        self.setMinimumSize(760, 480)
        self.resize(1100, 750)

        # Main window layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # ==========================================
        # Navigation header
        # ==========================================

        header = QFrame()
        header.setObjectName("catalogHeader")

        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(24, 14, 24, 14)
        header_layout.setSpacing(12)

        brand = QLabel(
            f'Movie<span style="color: {PRIMARY};">'
            'Match</span>'
        )
        brand.setObjectName("catalogBrand")

        # Shown only while the user's onboarding is incomplete (FR-08).
        self.onboarding_button = KeyboardButton(
            "Complete Onboarding"
        )
        self.onboarding_button.setProperty("role", "primary")
        self.onboarding_button.setMinimumHeight(40)
        self.onboarding_button.hide()

        self.account_button = KeyboardButton(
            "My Account"
        )
        self.recommendations_button = KeyboardButton(
            "Recommendations"
        )

        self.account_button.setMinimumHeight(40)
        self.recommendations_button.setMinimumHeight(40)

        self.onboarding_button.clicked.connect(
            self.resume_onboarding.emit
        )

        self.account_button.clicked.connect(
            self.open_account.emit
        )
        self.recommendations_button.clicked.connect(
            self.open_recommendations.emit
        )

        header_layout.addWidget(brand)
        header_layout.addStretch(1)
        header_layout.addWidget(self.onboarding_button)
        header_layout.addWidget(
            self.recommendations_button
        )
        header_layout.addWidget(self.account_button)

        layout.addWidget(header)

        # ==========================================
        # Main content
        # ==========================================

        content = QWidget()

        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(24, 20, 24, 20)
        content_layout.setSpacing(12)

        heading = QLabel("Explore movies")
        heading.setObjectName("catalogHeading")

        subtitle = QLabel(
            "Discover your next favorite movie."
        )
        subtitle.setProperty("role", "muted")

        content_layout.addWidget(heading)
        content_layout.addWidget(subtitle)
        content_layout.addSpacing(6)

        # ==========================================
        # Search controls
        # ==========================================

        search_layout = QHBoxLayout()
        search_layout.setSpacing(10)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "Search movies by title..."
        )
        self.search_input.setAccessibleName(
            "Search movies by title"
        )
        self.search_input.setMinimumHeight(44)

        self.search_input.textChanged.connect(
            self.on_search_text_changed
        )

        self.genre_filter = QComboBox()
        self.genre_filter.setAccessibleName(
            "Filter movies by genre"
        )
        self.genre_filter.addItem("All Genres", None)
        self.genre_filter.setMinimumWidth(150)
        self.genre_filter.setMinimumHeight(44)

        self.search_button = KeyboardButton("Search")
        self.search_button.setProperty("role", "primary")
        self.search_button.setMinimumHeight(44)
        self.search_button.setMinimumWidth(100)

        search_layout.addWidget(self.search_input, 1)
        search_layout.addWidget(self.genre_filter)
        search_layout.addWidget(self.search_button)

        content_layout.addLayout(search_layout)
        content_layout.addSpacing(8)

        # ==========================================
        # Results heading and status
        # ==========================================

        results_header = QHBoxLayout()

        results_title = QLabel("Browse movies")
        results_title.setProperty("role", "section")

        self.status_label = QLabel()
        self.status_label.setProperty("role", "muted")

        results_header.addWidget(results_title)
        results_header.addStretch(1)
        results_header.addWidget(self.status_label)

        content_layout.addLayout(results_header)

        # ==========================================
        # Scrollable movie results
        # ==========================================

        self.results_container = QWidget()

        self.results_layout = QVBoxLayout(
            self.results_container
        )
        self.results_layout.setContentsMargins(0, 0, 6, 0)
        self.results_layout.setSpacing(10)
        self.results_layout.addStretch()

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFocusPolicy(
            Qt.FocusPolicy.NoFocus
        )
        self.scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.scroll_area.setWidget(
            self.results_container
        )

        self.movie_navigator = MovieListNavigator(
            self.scroll_area
        )

        content_layout.addWidget(self.scroll_area, 1)

        # ==========================================
        # Pagination footer
        # ==========================================

        divider = QFrame()
        divider.setProperty("role", "divider")
        content_layout.addWidget(divider)

        pagination_layout = QHBoxLayout()
        pagination_layout.setSpacing(12)

        self.previous_button = KeyboardButton("Previous")
        self.next_button = KeyboardButton("Next")
        self.page_label = QLabel("Page 1")
        self.page_label.setProperty("role", "muted")

        self.previous_button.setMinimumWidth(110)
        self.next_button.setMinimumWidth(110)

        pagination_layout.addWidget(
            self.previous_button
        )
        pagination_layout.addStretch(1)
        pagination_layout.addWidget(self.page_label)
        pagination_layout.addStretch(1)
        pagination_layout.addWidget(self.next_button)

        content_layout.addLayout(pagination_layout)

        layout.addWidget(content, 1)

        # ==========================================
        # Search and pagination events
        # ==========================================

        self.search_button.clicked.connect(
            self.new_search
        )

        self.search_input.returnPressed.connect(
            self.new_search
        )

        self.genre_filter.currentIndexChanged.connect(
            self.new_search
        )

        self.previous_button.clicked.connect(
            self.previous_page
        )

        self.next_button.clicked.connect(
            self.next_page
        )

        # Keyboard shortcut
        self.search_shortcut = QShortcut(
            QKeySequence("Ctrl+F"),
            self,
        )

        self.search_shortcut.setContext(
            Qt.ShortcutContext.WindowShortcut
        )

        self.search_shortcut.activated.connect(
            self.focus_search
        )

        # Load genres and initial movies
        self.load_genres()
        self.search_movies()


    def focus_search(self):
        """Focus the search field and select its current text."""
        self.search_input.setFocus()
        self.search_input.selectAll()

    def load_genres(self):
        try:
            genres = self.catalog_service.get_genres()

            for genre in genres:
                self.genre_filter.addItem(genre, genre)

        except Exception as error:
            QMessageBox.critical(
                self,
                "Database Error",
                f"Unable to load genres: {error}",
            )

    def clear_results(self):
        self.movie_navigator.clear()
        clear_layout(self.results_layout)

    def search_movies(self):
        title = self.search_input.text().strip()
        genre = self.genre_filter.currentData()

        try:
            # The service counts pages from 1,
            # while the window counts from 0.
            movies = self.catalog_service.search(
                title=title,
                genre=genre,
                page=self.current_page + 1,
                page_size=self.page_size,
            )

            self.clear_results()

            if not movies:
                self.status_label.setText(
                    "No movies found."
                )

                self.previous_button.setEnabled(
                    self.current_page > 0
                )

                self.next_button.setEnabled(False)
                return

            for movie in movies:
                card = create_movie_card(
                    movie,
                    self.dataset_root,
                    self.movie_selected.emit,
                )

                self.results_layout.addWidget(card)
                self.movie_navigator.add_card(card)

            self.results_layout.addStretch()

            self.page_label.setText(
                f"Page {self.current_page + 1}"
            )

            self.previous_button.setEnabled(
                self.current_page > 0
            )

            self.next_button.setEnabled(
                len(movies) == self.page_size
            )

            self.status_label.setText(
                f"Showing {len(movies)} movie(s)."
            )

        except Exception as error:
            QMessageBox.critical(
                self,
                "Search Error",
                f"Unable to search movies: {error}",
            )

    def new_search(self, _index=None):
        self.current_page = 0
        self.search_movies()

    def on_search_text_changed(self, text):
        """Refresh the catalog when the search field is cleared."""
        if not text.strip():
            self.new_search()

    def next_page(self):
        self.current_page += 1
        self.search_movies()

    def previous_page(self):
        if self.current_page > 0:
            self.current_page -= 1
            self.search_movies()

    def set_onboarding_pending(self, pending: bool):
        """Show Complete Onboarding only while onboarding is incomplete."""
        self.onboarding_button.setVisible(pending)

    def reset_catalog(self):
        """Restore the catalog to its default browsing state."""

        # Prevent searches while resetting controls.
        self.search_input.blockSignals(True)
        self.genre_filter.blockSignals(True)

        # Restore default search and genre.
        self.search_input.clear()
        self.genre_filter.setCurrentIndex(0)

        # Re-enable signals.
        self.search_input.blockSignals(False)
        self.genre_filter.blockSignals(False)

        # Reload the first page.
        self.new_search()

    def closeEvent(self, event):
        super().closeEvent(event)

        if event.isAccepted():
            self.exit_requested.emit()
