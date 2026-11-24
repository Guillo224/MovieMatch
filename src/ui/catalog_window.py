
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
)

from src.services.catalog_service import CatalogService, PAGE_SIZE
from src.ui.movie_card_utils import create_movie_card
from src.ui.keyboard_button import KeyboardButton
from src.ui.movie_list_navigator import MovieListNavigator
from src.ui.layout_utils import clear_layout

class CatalogWindow(QWidget):
    open_account = pyqtSignal()
    open_recommendations = pyqtSignal()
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

        self.setWindowTitle("MovieMatch - Movie Catalog")
        self.resize(850, 650)

        layout = QVBoxLayout(self)

        # Account navigation
        account_layout = QHBoxLayout()
        account_layout.addStretch()

        self.account_button = KeyboardButton("My Account")
        account_layout.addWidget(self.account_button)

        self.recommendations_button = KeyboardButton(
            "Recommendations"
        )

        account_layout.addWidget(
            self.recommendations_button
        )

        layout.addLayout(account_layout)

        self.account_button.clicked.connect(
            self.open_account.emit
        )

        self.recommendations_button.clicked.connect(
            self.open_recommendations.emit
        )

        # Search controls
        search_layout = QHBoxLayout()

        self.search_input = QLineEdit()

        self.search_input.setPlaceholderText(
            "Search movies by title..."
        )

        self.search_input.setAccessibleName(
            "Search movies by title"
        )

        self.search_input.textChanged.connect(
            self.on_search_text_changed
        )

        self.genre_filter = QComboBox()

        self.genre_filter.setAccessibleName(
            "Filter movies by genre"
        )

        self.genre_filter.addItem("All Genres", None)

        self.search_button = KeyboardButton("Search")

        search_layout.addWidget(self.search_input)
        search_layout.addWidget(self.genre_filter)
        search_layout.addWidget(self.search_button)

        layout.addLayout(search_layout)

        # Results container
        self.results_container = QWidget()

        self.results_layout = QVBoxLayout(
            self.results_container
        )

        self.results_layout.addStretch()

        # Scrollable movie results
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)

        self.scroll_area.setWidget(
            self.results_container
        )

        # Reusable keyboard navigation
        self.movie_navigator = MovieListNavigator(
            self.scroll_area
        )

        layout.addWidget(self.scroll_area)

        # Pagination controls
        pagination_layout = QHBoxLayout()

        self.previous_button = KeyboardButton("Previous")
        self.next_button = KeyboardButton("Next")
        self.page_label = QLabel("Page 1")

        pagination_layout.addWidget(self.previous_button)
        pagination_layout.addWidget(self.page_label)
        pagination_layout.addWidget(self.next_button)

        layout.addLayout(pagination_layout)

        # Status message
        self.status_label = QLabel()
        layout.addWidget(self.status_label)

        # Search events
        self.search_button.clicked.connect(
            self.new_search
        )

        self.search_input.returnPressed.connect(
            self.new_search
        )

        self.genre_filter.currentIndexChanged.connect(
            self.new_search
        )

        # Pagination events
        self.previous_button.clicked.connect(
            self.previous_page
        )

        self.next_button.clicked.connect(
            self.next_page
        )

        # Keyboard shortcuts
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
