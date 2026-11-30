
"""Asynchronous GUI for personalized or popular recommendations."""

from pathlib import Path

from PyQt6.QtCore import Qt, QThread, pyqtSignal, pyqtSlot
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from src.services.recommendation_service import RecommendationService
from src.ui.keyboard_button import KeyboardButton
from src.ui.movie_card import MovieCard
from src.ui.movie_list_navigator import MovieListNavigator
from src.ui.theme import PRIMARY


class _RecommendationWorker(QThread):
    completed = pyqtSignal(int, object)
    failed = pyqtSignal(int, str)

    def __init__(self, service, user_id, request_id):
        super().__init__()
        self._service = service
        self._user_id = user_id
        self._request_id = request_id

    def run(self):
        try:
            result = self._service.get_recommendations(
                self._user_id, n=10
            )
        except Exception as error:  # noqa: BLE001
            # Forward unexpected worker failures to the GUI
            # instead of allowing them to escape the thread.
            self.failed.emit(self._request_id, str(error))
        else:
            self.completed.emit(self._request_id, result)


class RecommendationsWindow(QWidget):
    movie_selected = pyqtSignal(int)
    back_to_catalog = pyqtSignal()

    def __init__(
        self,
        recommendation_service: RecommendationService,
        dataset_root: str | Path = ".",
    ):
        super().__init__()

        self.recommendation_service = recommendation_service
        self.dataset_root = Path(dataset_root)

        self._user_id = None
        self._request_id = 0
        self._workers = set()

        self.setWindowTitle("MovieMatch — Recommendations")
        self.setProperty("page", True)
        self.setMinimumSize(760, 480)
        self.resize(1200, 800)

        self._build_layout()

        self.movie_navigator = MovieListNavigator(
            self.scroll_area
        )

    # ==========================================
    # Interface
    # ==========================================

    def _build_layout(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Branded navigation header
        header = QFrame()
        header.setObjectName("catalogHeader")

        navigation = QHBoxLayout(header)
        navigation.setContentsMargins(24, 14, 24, 14)
        navigation.setSpacing(12)

        brand = QLabel(
            f'Movie<span style="color: {PRIMARY};">'
            'Match</span>'
        )
        brand.setObjectName("catalogBrand")

        self.back_button = KeyboardButton("Back to Catalog")
        self.back_button.setMinimumHeight(40)
        self.back_button.clicked.connect(
            self.back_to_catalog.emit
        )

        navigation.addWidget(brand)
        navigation.addStretch(1)
        navigation.addWidget(self.back_button)

        layout.addWidget(header)

        # Main content
        content = QWidget()
        content.setProperty("page", True)

        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(24, 24, 24, 24)
        content_layout.setSpacing(12)

        eyebrow = QLabel("DISCOVER SOMETHING NEW")
        eyebrow.setObjectName("recommendationEyebrow")

        self.heading_label = QLabel("Recommended for you.")
        self.heading_label.setObjectName(
            "recommendationHeading"
        )
        self.heading_label.setWordWrap(True)

        self.description_label = QLabel(
            "Discover movies selected for you."
        )
        self.description_label.setProperty("role", "muted")
        self.description_label.setWordWrap(True)

        content_layout.addWidget(eyebrow)
        content_layout.addWidget(self.heading_label)
        content_layout.addWidget(self.description_label)
        content_layout.addSpacing(8)

        # Recommendation mode banner
        banner = QFrame()
        banner.setObjectName("recommendationBanner")

        banner_layout = QHBoxLayout(banner)
        banner_layout.setContentsMargins(16, 14, 16, 14)
        banner_layout.setSpacing(16)

        self.mode_icon = QLabel("✦")
        self.mode_icon.setObjectName("recommendationIcon")
        self.mode_icon.setFixedWidth(40)
        self.mode_icon.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        banner_details = QVBoxLayout()
        banner_details.setSpacing(4)

        self.mode_label = QLabel("Recommendations")
        self.mode_label.setObjectName("recommendationMode")
        self.mode_label.setWordWrap(True)

        self.mode_description = QLabel(
            "Your movie recommendations will appear here."
        )
        self.mode_description.setProperty("role", "muted")
        self.mode_description.setWordWrap(True)

        banner_details.addWidget(self.mode_label)
        banner_details.addWidget(self.mode_description)

        banner_layout.addWidget(self.mode_icon)
        banner_layout.addLayout(banner_details, 1)

        content_layout.addWidget(banner)
        content_layout.addSpacing(8)

        # Results heading and status
        results_header = QHBoxLayout()

        results_heading = QLabel("Your next favorite movie")
        results_heading.setProperty("role", "section")

        self.status_label = QLabel(
            "Log in to view recommendations."
        )
        self.status_label.setProperty("role", "muted")
        self.status_label.setWordWrap(True)

        results_header.addWidget(results_heading)
        results_header.addStretch(1)
        results_header.addWidget(self.status_label)

        content_layout.addLayout(results_header)

        # Movie results
        self.results_container = QWidget()

        self.results_layout = QVBoxLayout(
            self.results_container
        )
        self.results_layout.setContentsMargins(0, 0, 6, 0)
        self.results_layout.setSpacing(10)
        self.results_layout.addStretch(1)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFocusPolicy(
            Qt.FocusPolicy.NoFocus
        )
        self.scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.scroll_area.setWidget(self.results_container)

        content_layout.addWidget(self.scroll_area, 1)
        layout.addWidget(content, 1)

    def _reset_presentation(self):
        """Restore the neutral recommendation presentation."""

        self.heading_label.setText("Recommended for you.")
        self.description_label.setText(
            "Discover movies selected for you."
        )
        self.mode_icon.setText("✦")
        self.mode_label.setText("Recommendations")
        self.mode_description.setText(
            "Your movie recommendations will appear here."
        )

    def _update_presentation(self, personalized: bool):
        """Explain the recommendation mode to the user."""

        if personalized:
            self.heading_label.setText(
                "Recommended for you."
            )
            self.description_label.setText(
                "Discover movies inspired by your preferences."
            )
            self.mode_icon.setText("✦")
            self.mode_label.setText(
                "Personalized Recommendations"
            )
            self.mode_description.setText(
                "Selections based on your movie preferences."
            )
        else:
            self.heading_label.setText(
                "Discover popular movies."
            )
            self.description_label.setText(
                "Explore movies enjoyed by other viewers."
            )
            self.mode_icon.setText("★")
            self.mode_label.setText(
                "Popular Recommendations"
            )
            self.mode_description.setText(
                "Explore popular movies while we learn "
                "your preferences."
            )

    # ==========================================
    # Session and recommendation requests
    # ==========================================

    def set_user(self, user_id: int | None):
        """Set or clear the session and invalidate every earlier request."""

        self._user_id = user_id
        self._invalidate_requests()
        self._clear_results()
        self._reset_presentation()

        self.status_label.setText(
            "Log in to view recommendations."
            if user_id is None
            else "Ready."
        )

    def refresh(self):
        if self._user_id is None:
            self.set_user(None)
            return

        self._request_id += 1
        request_id = self._request_id

        self._clear_results()
        self._reset_presentation()

        self.status_label.setText(
            "Loading recommendations..."
        )
        self.mode_description.setText(
            "Finding movies you might enjoy..."
        )

        worker = _RecommendationWorker(
            self.recommendation_service,
            self._user_id,
            request_id,
        )

        self._workers.add(worker)

        worker.completed.connect(self._show_result)
        worker.failed.connect(self._show_error)
        worker.finished.connect(
            lambda w=worker: self._worker_finished(w)
        )

        worker.start()

    def _invalidate_requests(self):
        self._request_id += 1

    def _clear_results(self):
        self.movie_navigator.clear()

        while self.results_layout.count():
            item = self.results_layout.takeAt(0)

            if item.widget():
                item.widget().deleteLater()

        self.scroll_area.verticalScrollBar().setValue(0)

    # ==========================================
    # Recommendation results
    # ==========================================

    @pyqtSlot(int, object)
    def _show_result(self, request_id, result):
        if (
            request_id != self._request_id
            or self._user_id is None
        ):
            return

        self._clear_results()

        personalized = bool(result.personalized)
        self._update_presentation(personalized)

        if not result.items:
            self.status_label.setText(
                "No recommendations are available."
            )
            self.mode_description.setText(
                "There are no movies to display right now."
            )
            self.results_layout.addStretch(1)
            return

        for recommendation in result.items:
            card = MovieCard(
                recommendation.movie,
                self.dataset_root,
            )

            card.movie_selected.connect(
                self.movie_selected.emit
            )

            self.results_layout.addWidget(card)
            self.movie_navigator.add_card(card)

        # Preserve keyboard navigation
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

        self.results_layout.addStretch(1)

        self.status_label.setText(
            f"Showing {len(result.items)} movie(s)."
        )

    @pyqtSlot(int, str)
    def _show_error(self, request_id, message):
        if (
            request_id != self._request_id
            or self._user_id is None
        ):
            return

        self._clear_results()
        self._reset_presentation()

        self.mode_description.setText(
            "Recommendations could not be loaded."
        )

        self.status_label.setText(
            f"Unable to load recommendations: {message}"
        )

        self.results_layout.addStretch(1)

    # ==========================================
    # Worker lifecycle
    # ==========================================

    def _worker_finished(self, worker):
        self._workers.discard(worker)
        worker.deleteLater()

    def wait_for_workers(self):
        """Wait for active recommendation workers to finish."""

        for worker in tuple(self._workers):
            if worker.isRunning():
                worker.wait()

    # ==========================================
    # Window and keyboard events
    # ==========================================

    def closeEvent(self, event):
        self._invalidate_requests()
        super().closeEvent(event)

    def showEvent(self, event):
        super().showEvent(event)
        self.back_button.setFocus()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.back_to_catalog.emit()
            event.accept()
            return

        super().keyPressEvent(event)
