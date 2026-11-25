"""Asynchronous GUI for personalized or popular recommendations."""

from pathlib import Path

from PyQt6.QtCore import QThread, pyqtSignal, pyqtSlot, Qt
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QScrollArea,
)

from src.services.recommendation_service import RecommendationService
from src.ui.movie_card import MovieCard
from src.ui.keyboard_button import KeyboardButton
from src.ui.movie_list_navigator import MovieListNavigator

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
            result = self._service.get_recommendations(self._user_id, n=10)
        except Exception as error:
            self.failed.emit(self._request_id, str(error))
        else:
            self.completed.emit(self._request_id, result)

class RecommendationsWindow(QWidget):
    movie_selected = pyqtSignal(int)
    back_to_catalog = pyqtSignal()

    def __init__(self, recommendation_service: RecommendationService,
                 dataset_root: str | Path = "."):
        super().__init__()
        self.recommendation_service = recommendation_service
        self.dataset_root = Path(dataset_root)
        self._user_id = None
        self._request_id = 0
        self._workers = set()

        self.setWindowTitle("MovieMatch - Recommendations")
        self.resize(1200, 800)
        layout = QVBoxLayout(self)
        navigation = QHBoxLayout()
        self.back_button = KeyboardButton("Back to Catalog")
        self.back_button.clicked.connect(self.back_to_catalog.emit)
        navigation.addWidget(self.back_button)
        navigation.addStretch()
        layout.addLayout(navigation)
        self.mode_label = QLabel("Recommendations")
        layout.addWidget(self.mode_label)
        self.status_label = QLabel("Log in to view recommendations.")
        layout.addWidget(self.status_label)
        self.results_container = QWidget()
        self.results_layout = QVBoxLayout(self.results_container)
        self.results_layout.addStretch()
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.scroll_area.setWidget(self.results_container)
        layout.addWidget(self.scroll_area)
        self.movie_navigator = MovieListNavigator(self.scroll_area)
        self.setTabOrder(self.back_button, self.scroll_area)

    def set_user(self, user_id: int | None):
        """Set or clear the session and invalidate every earlier request."""
        self._user_id = user_id
        self._invalidate_requests()
        self._clear_results()
        self.mode_label.setText("Recommendations")
        self.status_label.setText(
            "Log in to view recommendations." if user_id is None else "Ready."
        )

    def refresh(self):
        if self._user_id is None:
            self.set_user(None)
            return
        self._request_id += 1
        request_id = self._request_id
        self._clear_results()
        self.mode_label.setText("Recommendations")
        self.status_label.setText("Loading recommendations...")
        worker = _RecommendationWorker(
            self.recommendation_service, self._user_id, request_id
        )
        self._workers.add(worker)
        worker.completed.connect(self._show_result)
        worker.failed.connect(self._show_error)
        worker.finished.connect(lambda w=worker: self._worker_finished(w))
        worker.start()

    def _invalidate_requests(self):
        self._request_id += 1

    def _clear_results(self):
        self.movie_navigator.clear()
        while self.results_layout.count():
            item = self.results_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    @pyqtSlot(int, object)
    def _show_result(self, request_id, result):
        if request_id != self._request_id or self._user_id is None:
            return
        self._clear_results()
        personalized = bool(result.personalized)
        self.mode_label.setText(
            "Personalized Recommendations" if personalized
            else "Popular Recommendations"
        )
        if not result.items:
            self.status_label.setText("No recommendations are available.")
            self.results_layout.addStretch()
            return
        for recommendation in result.items:
            card = MovieCard(recommendation.movie, self.dataset_root)
            card.movie_selected.connect(self.movie_selected.emit)
            self.results_layout.addWidget(card)
            self.movie_navigator.add_card(card)
        if self.movie_navigator.cards:
            self.setTabOrder(self.back_button, self.movie_navigator.cards[0])
            for current, following in zip(
                self.movie_navigator.cards, self.movie_navigator.cards[1:]
            ):
                self.setTabOrder(current, following)
            self.setTabOrder(self.movie_navigator.cards[-1], self.back_button)
        self.results_layout.addStretch()
        self.status_label.setText(f"Showing {len(result.items)} movie(s).")

    @pyqtSlot(int, str)
    def _show_error(self, request_id, message):
        if request_id != self._request_id or self._user_id is None:
            return
        self._clear_results()
        self.mode_label.setText("Recommendations")
        self.status_label.setText(f"Unable to load recommendations: {message}")
        self.results_layout.addStretch()

    def _worker_finished(self, worker):
        self._workers.discard(worker)
        worker.deleteLater()

    def wait_for_workers(self):
        """Wait for active recommendation workers to finish."""
        for worker in tuple(self._workers):
            if worker.isRunning():
                worker.wait()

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

