import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import threading

from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QLabel

from src.models.movie import Movie
from src.models.recommendation import Recommendation, RecommendationResult
from src.ui.recommendations_window import RecommendationsWindow


def movie(mid, title):
    return Movie(mid, title, 2000, genres=["Drama"], avg_rating=4.0)


def test_personalized_and_popular_display(qtbot):
    class Service:
        def get_recommendations(self, user_id, n):
            return RecommendationResult(user_id == 7, [Recommendation(movie(user_id, "Picked"))])

    window = RecommendationsWindow(Service())
    qtbot.addWidget(window)
    window.set_user(7)
    window.refresh()
    qtbot.waitUntil(lambda: window.status_label.text().startswith("Showing"))
    assert window.mode_label.text() == "Personalized Recommendations"
    qtbot.waitUntil(lambda: any(
        getattr(window.results_layout.itemAt(i).widget(), "movie", None)
        for i in range(window.results_layout.count())
    ))
    assert "Picked" in " ".join(x.text() for x in window.findChildren(QLabel))
    window.set_user(8)
    window.refresh()
    qtbot.waitUntil(lambda: window.mode_label.text() == "Popular Recommendations")
    assert window.status_label.text().startswith("Showing")
    assert any(
        getattr(window.results_layout.itemAt(i).widget(), "movie", None)
        for i in range(window.results_layout.count())
    )


def test_empty_error_selection_and_back(qtbot):
    class Service:
        def get_recommendations(self, user_id, n):
            if user_id == 3:
                raise RuntimeError("offline")
            items = [] if user_id == 2 else [Recommendation(movie(44, "Select me"))]
            return RecommendationResult(False, items)

    window = RecommendationsWindow(Service())
    qtbot.addWidget(window)
    window.set_user(1)
    window.refresh()
    selected = []
    window.movie_selected.connect(selected.append)
    qtbot.waitUntil(lambda: window.status_label.text().startswith("Showing"))
    QTest.mouseClick(window.findChild(QLabel, "") or window.results_container, Qt.MouseButton.LeftButton)
    card = window.results_layout.itemAt(0).widget()
    card.movie_selected.emit(44)
    assert selected == [44]
    back = []
    window.back_to_catalog.connect(lambda: back.append(True))
    window.back_button.click()
    assert back == [True]
    window.set_user(2)
    window.refresh()
    qtbot.waitUntil(lambda: window.status_label.text() == "No recommendations are available.")
    window.set_user(3)
    window.refresh()
    qtbot.waitUntil(lambda: "offline" in window.status_label.text())


def test_loading_worker_thread_and_session_stale_result(qtbot):
    started = threading.Event()
    release = threading.Event()
    class Service:
        def get_recommendations(self, user_id, n):
            started.set()
            release.wait(3)
            return RecommendationResult(True, [Recommendation(movie(user_id, "Old"))])

    window = RecommendationsWindow(Service())
    qtbot.addWidget(window)
    window.set_user(1)
    window.refresh()
    assert started.wait(1)
    assert window.status_label.text() == "Loading recommendations..."
    window.set_user(2)
    release.set()
    qtbot.waitUntil(lambda: not window._workers, timeout=3000)
    assert window.status_label.text() == "Ready."
    assert not window.results_layout.count()


def test_new_request_invalidates_older_result(qtbot):
    started = threading.Event()
    release = threading.Event()
    class Service:
        def get_recommendations(self, user_id, n):
            if user_id == 1:
                started.set()
                release.wait(3)
            return RecommendationResult(user_id == 2, [Recommendation(movie(user_id, str(user_id)))])

    window = RecommendationsWindow(Service())
    qtbot.addWidget(window)
    window.set_user(1)
    window.refresh()
    assert started.wait(1)
    window.set_user(2)
    window.refresh()
    qtbot.waitUntil(lambda: window.status_label.text().startswith("Showing"))
    release.set()
    qtbot.waitUntil(lambda: not window._workers, timeout=3000)
    assert window.mode_label.text() == "Personalized Recommendations"
    assert "2" in " ".join(x.text() for x in window.findChildren(QLabel))


def test_keyboard_navigation_selects_recommendation_and_refreshes(qtbot):
    class Service:
        def get_recommendations(self, user_id, n):
            return RecommendationResult(True, [
                Recommendation(movie(10 + i, f"Movie {i}")) for i in range(3)
            ])

    window = RecommendationsWindow(Service())
    qtbot.addWidget(window)

    window.show()
    window.activateWindow()
    qtbot.waitUntil(window.isActiveWindow)

    selected = []
    window.movie_selected.connect(selected.append)

    window.set_user(1)
    window.refresh()

    qtbot.waitUntil(lambda: len(window.movie_navigator.cards) == 3)

    window.movie_navigator.focus_card(0)
    qtbot.waitUntil(lambda: window.movie_navigator.cards[0].hasFocus())

    qtbot.keyClick(window.movie_navigator.cards[0], Qt.Key.Key_Down)
    qtbot.waitUntil(lambda: window.movie_navigator.cards[1].hasFocus())

    assert len(window.movie_navigator.cards) == 3

    qtbot.keyClick(window.movie_navigator.cards[1], Qt.Key.Key_Home)
    qtbot.waitUntil(lambda: window.movie_navigator.cards[0].hasFocus())

    qtbot.keyClick(window.movie_navigator.cards[0], Qt.Key.Key_End)
    qtbot.waitUntil(lambda: window.movie_navigator.cards[-1].hasFocus())

    qtbot.keyClick(window.movie_navigator.cards[-1], Qt.Key.Key_Return)
    assert selected == [12]

    window.refresh()
    qtbot.waitUntil(lambda: len(window.movie_navigator.cards) == 3)

    window.movie_navigator.focus_card(0)
    qtbot.waitUntil(lambda: window.movie_navigator.cards[0].hasFocus())

    qtbot.keyClick(window.movie_navigator.cards[0], Qt.Key.Key_Down)
    qtbot.waitUntil(lambda: window.movie_navigator.cards[1].hasFocus())

    window.set_user(None)
    assert window.movie_navigator.cards == []

    back = []
    window.back_to_catalog.connect(lambda: back.append(True))

    qtbot.keyClick(window, Qt.Key.Key_Escape)
    assert back == [True]
