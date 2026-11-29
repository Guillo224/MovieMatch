
from pathlib import Path

from PyQt6.QtWidgets import (
    QLabel,
    QHBoxLayout,
    QVBoxLayout,
)
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import Qt, pyqtSignal

from src.models.movie import Movie
from src.services.catalog_service import visible_genres
from src.ui.styled_widget import StyledWidget


class MovieCard(StyledWidget):
    movie_selected = pyqtSignal(int)

    def __init__(
        self,
        movie: Movie,
        dataset_root: str | Path = ".",
        presentation: str = "list",
    ):
        super().__init__()

        if presentation not in ("list", "poster"):
            raise ValueError(
                "presentation must be 'list' or 'poster'"
            )

        self.movie = movie
        self.dataset_root = Path(dataset_root)
        self.presentation = presentation

        self.setObjectName("movieCard")

        # Shared poster widget
        self.poster_label = QLabel()
        self.poster_label.setObjectName("movieCardPoster")
        self.poster_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        if self.presentation == "poster":
            self.poster_label.setFixedSize(160, 240)
            self._build_poster_layout()
        else:
            self.poster_label.setFixedSize(100, 150)
            self._build_list_layout()

        self._load_poster()

        # Shared mouse and keyboard accessibility
        self.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        self.setFocusPolicy(
            Qt.FocusPolicy.StrongFocus
        )
        self.setAccessibleName(str(movie.title))
        self.setAccessibleDescription(
            "Press Enter or Space to view movie details."
        )

        for label in self.findChildren(QLabel):
            label.setAttribute(
                Qt.WidgetAttribute.WA_TransparentForMouseEvents,
                True,
            )

    def _build_list_layout(self):
        """Build the existing horizontal movie card."""

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 12, 16, 12)
        layout.setSpacing(20)

        details = QVBoxLayout()
        details.setSpacing(6)

        title = QLabel(str(self.movie.title))
        title.setObjectName("movieCardTitle")
        title.setTextFormat(Qt.TextFormat.PlainText)
        title.setWordWrap(True)

        year = self.movie.release_year
        genres = visible_genres(self.movie.genres)

        year_label = QLabel(
            f"Year: {year if year is not None else 'Unknown'}"
        )
        year_label.setObjectName("movieCardMetadata")

        genres_label = QLabel(
            f"Genres: {', '.join(genres) if genres else 'Unknown'}"
        )
        genres_label.setObjectName("movieCardMetadata")
        genres_label.setWordWrap(True)

        rating_label = QLabel(self._format_rating())
        rating_label.setObjectName("movieCardRating")

        details.addWidget(title)
        details.addWidget(year_label)
        details.addWidget(genres_label)
        details.addStretch(1)
        details.addWidget(rating_label)

        arrow = QLabel("›")
        arrow.setObjectName("movieCardArrow")
        arrow.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        arrow.setFixedWidth(20)

        layout.addWidget(
            self.poster_label,
            alignment=Qt.AlignmentFlag.AlignVCenter,
        )
        layout.addLayout(details, 1)
        layout.addWidget(arrow)

    def _build_poster_layout(self):
        """Build a compact, vertical poster card."""

        self.setFixedWidth(184)
        self.setFixedHeight(360)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(6)

        layout.addWidget(
            self.poster_label,
            alignment=Qt.AlignmentFlag.AlignHCenter,
        )

        title = QLabel(str(self.movie.title))
        title.setObjectName("posterCardTitle")
        title.setTextFormat(Qt.TextFormat.PlainText)
        title.setWordWrap(True)
        title.setAlignment(
            Qt.AlignmentFlag.AlignLeft
            | Qt.AlignmentFlag.AlignTop
        )
        title.setFixedHeight(44)
        title.setToolTip(str(self.movie.title))

        year = self.movie.release_year

        year_label = QLabel(
            str(year) if year is not None else "Unknown year"
        )
        year_label.setObjectName("posterCardMetadata")

        rating_label = QLabel(self._format_rating())
        rating_label.setObjectName("posterCardRating")

        layout.addWidget(title)
        layout.addWidget(year_label)
        layout.addStretch(1)
        layout.addWidget(rating_label)

    def _format_rating(self):
        """Return the movie rating for either presentation."""

        rating = self.movie.avg_rating

        if rating is None:
            return "Not rated"

        return f"★ {rating:.1f}/5"

    def _load_poster(self):
        """Load and scale the poster for the current layout."""

        poster_path = getattr(
            self.movie, "poster_path", None
        )

        if poster_path:
            full_poster_path = Path(poster_path)

            if not full_poster_path.is_absolute():
                full_poster_path = (
                    self.dataset_root / full_poster_path
                )

            pixmap = QPixmap(str(full_poster_path))

            if not pixmap.isNull():
                self.poster_label.setPixmap(
                    pixmap.scaled(
                        self.poster_label.size(),
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
                return

        self.poster_label.setText("No Poster")

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.movie_selected.emit(
                self.movie.movie_id
            )

        super().mousePressEvent(event)

    def keyPressEvent(self, event):
        if event.key() in (
            Qt.Key.Key_Return,
            Qt.Key.Key_Enter,
            Qt.Key.Key_Space,
        ):
            if not event.isAutoRepeat():
                self.movie_selected.emit(
                    self.movie.movie_id
                )

            event.accept()
            return

        super().keyPressEvent(event)
