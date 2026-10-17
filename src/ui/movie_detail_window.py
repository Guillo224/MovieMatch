"""
movie_detail_window.py - Movie detail screen (FR-07, issue #12).

Opens when the user picks a movie in the Catalog. It asks CatalogService
for the full Movie and only displays it, with no SQL or search logic.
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
)

from src.database.errors import DatabaseError, RecordNotFoundError
from src.models.movie import Movie
from src.services.catalog_service import CatalogService


class MovieDetailWindow(QWidget):
    def __init__(
        self,
        catalog_service: CatalogService,
        dataset_root: str | Path = ".",
    ):
        super().__init__()

        self._service = catalog_service
        self.dataset_root = Path(dataset_root)

        self.setWindowTitle("MovieMatch - Movie details")
        self.setMinimumWidth(650)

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

        self.poster_label = QLabel()
        self.poster_label.setFixedSize(200, 300)
        self.poster_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

    def _build_layout(self):
        layout = QHBoxLayout()

        details_layout = QVBoxLayout()
        details_layout.addWidget(self.title_label)
        details_layout.addWidget(self.info_label)
        details_layout.addWidget(self.genres_label)
        details_layout.addWidget(self.cast_label)
        details_layout.addWidget(QLabel("Synopsis:"))
        details_layout.addWidget(self.synopsis_label)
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