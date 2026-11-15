from pathlib import Path
from PyQt6.QtCore import pyqtSignal

from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLineEdit,
    QComboBox,
    QPushButton,
    QLabel,
    QScrollArea,
    QMessageBox,
)

from src.services.catalog_service import CatalogService, PAGE_SIZE
from src.ui.movie_card import MovieCard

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
        
        # The window only talks to the service layer, never to the repository
        self.catalog_service = catalog_service
        self.dataset_root = Path(dataset_root)
        
        # Same page size the service uses, so both always agree
        self.page_size = PAGE_SIZE
        self.current_page = 0

        self.setWindowTitle("MovieMatch - Movie Catalog")
        self.resize(850, 650)

        layout = QVBoxLayout(self)

        # Account Navigation
        account_layout = QHBoxLayout()

        account_layout.addStretch()

        self.account_button = QPushButton("My Account")
        account_layout.addWidget(self.account_button)
        self.recommendations_button = QPushButton("Recommendations")
        account_layout.addWidget(self.recommendations_button)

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
        self.search_input.textChanged.connect(self.on_search_text_changed)

        self.genre_filter = QComboBox()
        self.genre_filter.addItem("All Genres", None)

        self.search_button = QPushButton("Search")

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

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setWidget(self.results_container)

        layout.addWidget(scroll_area)

        pagination_layout = QHBoxLayout()

        self.previous_button = QPushButton("Previous")
        self.next_button = QPushButton("Next")
        self.page_label = QLabel("Page 1")

        pagination_layout.addWidget(self.previous_button)
        pagination_layout.addWidget(self.page_label)
        pagination_layout.addWidget(self.next_button)

        layout.addLayout(pagination_layout)

        # Status message
        self.status_label = QLabel()
        layout.addWidget(self.status_label)

        # Connect events
        self.search_button.clicked.connect(self.new_search)
        self.search_input.returnPressed.connect(self.new_search)

        self.genre_filter.currentIndexChanged.connect(
            self.new_search
        )

        self.previous_button.clicked.connect(self.previous_page)
        self.next_button.clicked.connect(self.next_page)

        # Load genres and initial movies
        self.load_genres()
        self.search_movies()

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
        while self.results_layout.count():
            item = self.results_layout.takeAt(0)

            if item.widget():
                item.widget().deleteLater()

   
    def search_movies(self):
        title = self.search_input.text().strip()
        genre = self.genre_filter.currentData()

        try:
            
            # The service counts pages from 1, the window counts from 0
            movies = self.catalog_service.search(
                title=title,
                genre=genre,
                page=self.current_page + 1,
                page_size=self.page_size,
            )

            self.clear_results()

            if not movies:
                self.status_label.setText("No movies found.")
                self.previous_button.setEnabled(
                    self.current_page > 0
                )
                self.next_button.setEnabled(False)
                return

            for movie in movies:
                card = MovieCard(
                    movie,
                    dataset_root=self.dataset_root,
                )

                card.movie_selected.connect(
                    self.movie_selected.emit
                )

                self.results_layout.addWidget(card)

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

        # Prevent the controls from triggering searches while resetting.
        self.search_input.blockSignals(True)
        self.genre_filter.blockSignals(True)

        # Restore the default search and genre.
        self.search_input.clear()
        self.genre_filter.setCurrentIndex(0)

        # Re-enable the controls' signals.
        self.search_input.blockSignals(False)
        self.genre_filter.blockSignals(False)

        # Return to the first page and reload default results.
        self.new_search()

    def closeEvent(self, event):
        super().closeEvent(event)

        if event.isAccepted():
            self.exit_requested.emit()

