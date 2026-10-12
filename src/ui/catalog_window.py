"""
catalog_window.py - Catalog screen (FR-03, issue #12).

This window only shows data and reacts to clicks. Every search goes
through CatalogService, so the window never touches SQL (it's the
View + Controller part of MVC, and CatalogService talks to the Model).
"""

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget,
    QLabel,
    QLineEdit,
    QPushButton,
    QComboBox,
    QListWidget,
    QListWidgetItem,
    QHBoxLayout,
    QVBoxLayout,
    QMessageBox,
)

from src.database.errors import DatabaseError
from src.services.catalog_service import CatalogService, PAGE_SIZE

# First option of the genre box. It's only display text, so it lives in
# the window and never reaches the service.
ALL_GENRES = "All genres"


class CatalogWindow(QWidget):
    # Sent with the movie_id when the user opens a movie. The window
    # doesn't know who listens; main.py connects it to the detail view.
    movie_selected = pyqtSignal(int)

    def __init__(self, catalog_service: CatalogService):
        super().__init__()

        # Same idea as LoginWindow: the service comes in from main.py.
        self._service = catalog_service
        self._page = 1

        self.setWindowTitle("MovieMatch - Catalog")
        self.setMinimumSize(600, 500)

        self._build_widgets()
        self._build_layout()

        # Show the first page of the catalog as soon as the window opens.
        self._load_page()

    # ---------- building the window ----------

    def _build_widgets(self):
        # Title search. Pressing Enter or the button runs the search.
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search by title...")
        self.search_input.returnPressed.connect(self._new_search)

        self.search_button = QPushButton("Search")
        self.search_button.clicked.connect(self._new_search)

        # Genre filter. The list of genres comes from the database.
        self.genre_box = QComboBox()
        self.genre_box.addItem(ALL_GENRES)
        self.genre_box.addItems(self._load_genres())
        # Picking a genre runs the search right away, no button needed.
        self.genre_box.currentIndexChanged.connect(self._new_search)

        # One row per movie. Double-click (or Enter) opens the movie.
        self.results_list = QListWidget()
        self.results_list.itemActivated.connect(self._open_selected)

        # Paging controls under the list.
        self.previous_button = QPushButton("< Previous")
        self.previous_button.clicked.connect(self._previous_page)

        self.next_button = QPushButton("Next >")
        self.next_button.clicked.connect(self._next_page)

        self.page_label = QLabel()
        self.status_label = QLabel()

    def _build_layout(self):
        search_row = QHBoxLayout()
        search_row.addWidget(self.search_input)
        search_row.addWidget(self.genre_box)
        search_row.addWidget(self.search_button)

        paging_row = QHBoxLayout()
        paging_row.addWidget(self.previous_button)
        paging_row.addWidget(self.page_label)
        paging_row.addWidget(self.next_button)

        layout = QVBoxLayout()
        layout.addWidget(QLabel("Movie Catalog"))
        layout.addLayout(search_row)
        layout.addWidget(self.results_list)
        layout.addWidget(self.status_label)
        layout.addLayout(paging_row)

        self.setLayout(layout)

    def _load_genres(self):
        # If the genres can't be read, the window still opens with only
        # "All genres" instead of crashing.
        try:
            return self._service.get_genres()
        except DatabaseError as error:
            self._show_error("Could not load genres", error)
            return []

    # ---------- reacting to the user ----------

    def _new_search(self):
        # A new search always starts again from the first page.
        self._page = 1
        self._load_page()

    def _next_page(self):
        self._page += 1
        self._load_page()

    def _previous_page(self):
        if self._page > 1:
            self._page -= 1
            self._load_page()

    def _open_selected(self, item):
        # Read the movie_id we hid in the row and let the listeners know.
        movie_id = item.data(Qt.ItemDataRole.UserRole)
        self.movie_selected.emit(movie_id)

    # ---------- showing results ----------

    def _load_page(self):
        try:
            movies = self._service.search(
                title=self.search_input.text(),
                genre=self._selected_genre(),
                page=self._page,
            )
        except DatabaseError as error:
            # Leave the window usable with an empty list and a clear message.
            self._show_error("Could not load movies", error)
            self._show_movies([])
            self.status_label.setText("Could not load movies.")
            return

        self._show_movies(movies)

    def _selected_genre(self):
        # "All genres" means no filter, so the service gets None.
        genre = self.genre_box.currentText()
        return None if genre == ALL_GENRES else genre

    def _show_movies(self, movies):
        self.results_list.clear()

        for movie in movies:
            item = QListWidgetItem(self._format_movie(movie))
            # Keep the movie_id hidden inside the row, so opening a movie
            # doesn't depend on searching by its title again.
            item.setData(Qt.ItemDataRole.UserRole, movie.movie_id)
            self.results_list.addItem(item)

        self.page_label.setText(f"Page {self._page}")
        self.previous_button.setEnabled(self._page > 1)
        # A full page means there might be more movies after it.
        self.next_button.setEnabled(len(movies) == PAGE_SIZE)

        if movies:
            self.status_label.setText(f"{len(movies)} movies on this page")
        else:
            self.status_label.setText("No movies found.")

    @staticmethod
    def _format_movie(movie):
        # Example: "Toy Story (1995)  ★ 3.9"
        year = f" ({movie.release_year})" if movie.release_year else ""
        rating = f"  ★ {movie.avg_rating:.1f}" if movie.avg_rating is not None else ""
        return f"{movie.title}{year}{rating}"

    # ---------- errors ----------

    def _show_error(self, title, error):
        # The only place this window shows errors. The messages already
        # come written for the user from errors.py (issue #9).
        QMessageBox.critical(self, title, str(error))