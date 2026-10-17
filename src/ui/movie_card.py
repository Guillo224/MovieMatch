from pathlib import Path

from PyQt6.QtWidgets import (
    QWidget,
    QLabel,
    QHBoxLayout,
    QVBoxLayout,
)
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import Qt, pyqtSignal

from src.models.movie import Movie


class MovieCard(QWidget):
    movie_selected = pyqtSignal(int)

    def __init__(
        self,
        movie: Movie,
        dataset_root: str | Path = ".",
    ):

        super().__init__()

        self.movie = movie
        self.dataset_root = Path(dataset_root)

        layout = QHBoxLayout()

        # Poster
        self.poster_label = QLabel()
        self.poster_label.setFixedSize(100, 150)
        self.poster_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        poster_path = getattr(movie, "poster_path", None)

        if poster_path:
            full_poster_path = Path(poster_path)

            if not full_poster_path.is_absolute():
                full_poster_path = self.dataset_root / full_poster_path

            pixmap = QPixmap(str(full_poster_path))

            if not pixmap.isNull():
                self.poster_label.setPixmap(
                    pixmap.scaled(
                        100,
                        150,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
            else:
                self.poster_label.setText("No Poster")
        else:
            self.poster_label.setText("No Poster")
        # Movie information
        details = QVBoxLayout()

        title = QLabel(str(movie.title))
        title.setWordWrap(True)

        year = movie.release_year
        genres = movie.genres
        rating = movie.avg_rating

        year_label = QLabel(
            f"Year: {year if year is not None else 'Unknown'}"
        )

        genres_label = QLabel(
            f"Genres: {', '.join(genres) if genres else 'Unknown'}"
        )
        genres_label.setWordWrap(True)

        rating_label = QLabel(
            f"Average Rating: {rating:.1f}/5"
            if rating is not None
            else "Average Rating: Not rated"
        )

        details.addWidget(title)
        details.addWidget(year_label)
        details.addWidget(genres_label)
        details.addWidget(rating_label)
        details.addStretch()

        layout.addWidget(self.poster_label)
        layout.addLayout(details)

        self.setLayout(layout)

        # Make the card and its labels respond to selection.
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        for label in self.findChildren(QLabel):
            label.setAttribute(
                Qt.WidgetAttribute.WA_TransparentForMouseEvents,
                True,
            )
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.movie_selected.emit(self.movie.movie_id)

        super().mousePressEvent(event)