"""
movie_detail_window.py - Movie detail screen (FR-07, issue #12).

Opens when the user picks a movie in the Catalog. It asks CatalogService
for the full Movie and only displays it, with no SQL or search logic.
"""

from PyQt6.QtWidgets import QWidget, QLabel, QVBoxLayout, QMessageBox

from src.database.errors import DatabaseError, RecordNotFoundError
from src.models.movie import Movie
from src.services.catalog_service import CatalogService


class MovieDetailWindow(QWidget):
    def __init__(self, catalog_service: CatalogService):
        super().__init__()

        self._service = catalog_service

        self.setWindowTitle("MovieMatch - Movie details")
        self.setMinimumWidth(450)

        self._build_widgets()
        self._build_layout()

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

    def _build_layout(self):
        layout = QVBoxLayout()
        layout.addWidget(self.title_label)
        layout.addWidget(self.info_label)
        layout.addWidget(self.genres_label)
        layout.addWidget(self.cast_label)
        layout.addWidget(QLabel("Synopsis:"))
        layout.addWidget(self.synopsis_label)
        # Push everything to the top when the window is taller than needed.
        layout.addStretch()

        self.setLayout(layout)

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

        self._fill(movie)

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

    @staticmethod
    def _format_info(movie):
        # Example: "1995  ·  ★ 3.9 (1,000 ratings)"
        parts = []
        if movie.release_year:
            parts.append(str(movie.release_year))
        if movie.avg_rating is not None:
            parts.append(f"★ {movie.avg_rating:.1f} ({movie.rating_count:,} ratings)")
        return "  ·  ".join(parts)