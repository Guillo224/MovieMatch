# GUI tests for the Movie detail window (issues #12 and #22).
# The Catalog window from main has its own tests in test_catalog_window.py.

import os
from unittest.mock import Mock, call

# "offscreen" lets Qt build windows without a real screen, so these tests
# also run in the GitLab CI. Must be set before Qt starts.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

# Skip this file instead of failing if PyQt6 can't load on a machine.
QtWidgets = pytest.importorskip("PyQt6.QtWidgets")

from db.db_init import get_connection
from src.database.movie_repository import MovieRepository
from src.database.rating_repository import RatingRepository
from src.database.user_repository import UserRepository
from src.database.watchlist_repository import WatchlistRepository
from src.models.movie import Movie
from src.services.catalog_service import CatalogService
from src.services.errors import MovieNotFoundError, ServiceError
from src.services.rating_service import RatingService
from src.services.watchlist_service import WatchlistService
from src.ui.movie_detail_window import MovieDetailWindow


@pytest.fixture(scope="module")
def app():
    # Qt needs exactly one QApplication before any window is created.
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


@pytest.fixture(autouse=True)
def messages(monkeypatch):
    # A real QMessageBox waits for a click and freezes the test run, so
    # every test in this file gets a fake one that just records the message.
    shown = []

    def record(parent, title, text):
        shown.append((title, text))

    monkeypatch.setattr(QtWidgets.QMessageBox, "critical", record)
    monkeypatch.setattr(QtWidgets.QMessageBox, "warning", record)
    return shown


@pytest.fixture
def service(tmp_path):
    path = tmp_path / "test_movies.db"
    get_connection(str(path)).close()

    repository = MovieRepository(path)
    repository.save_movie(Movie(
        1, "Toy Story", 1995, avg_rating=3.9, rating_count=1000,
        synopsis="A cowboy doll feels threatened when a new space toy arrives.",
        genres=["Animation", "Comedy"], cast_names=["Tom Hanks", "Tim Allen"]))
    # A movie with missing data, to check the fallback texts.
    repository.save_movie(Movie(
        2, "Jumanji", 1995, avg_rating=3.3, rating_count=500,
        genres=["Adventure"]))

    return CatalogService(repository)


class BrokenService:
    # Stands in for CatalogService when the database can't be reached.
    # The window can't tell the difference, thanks to dependency injection.
    def get_movie_details(self, movie_id):
        raise ServiceError("The database is not available right now.")


class MissingMovieService:
    def get_movie_details(self, movie_id):
        raise MovieNotFoundError(f"Movie {movie_id} was not found.")


def test_detail_window_shows_every_field(app, service):
    detail = MovieDetailWindow(service)
    detail.show_movie(1)

    assert detail.title_label.text() == "Toy Story"
    assert detail.info_label.text() == "1995  ·  ★ 3.9 (1,000 ratings)"
    assert detail.genres_label.text() == "Genres: Animation, Comedy"
    assert detail.cast_label.text() == "Cast: Tom Hanks, Tim Allen"
    assert detail.synopsis_label.text().startswith("A cowboy doll")

    detail.close()


def test_detail_window_handles_missing_cast_and_synopsis(app, service):
    detail = MovieDetailWindow(service)
    detail.show_movie(2)

    assert detail.cast_label.text() == "Cast: Not available"
    assert detail.synopsis_label.text() == "No synopsis available."

    detail.close()


def test_detail_window_warns_when_movie_does_not_exist(
    app, service, messages
):
    detail = MovieDetailWindow(service)
    detail.show_movie(999)

    assert messages == [
        ("Movie not found", "Movie 999 was not found.")
    ]
    assert not detail.isVisible()

    detail.close()


def test_detail_window_handles_movie_not_found_service_error(
    app, qtbot, monkeypatch
):
    warning = Mock()
    critical = Mock()

    monkeypatch.setattr(QtWidgets.QMessageBox, "warning", warning)
    monkeypatch.setattr(QtWidgets.QMessageBox, "critical", critical)

    detail = MovieDetailWindow(MissingMovieService())
    qtbot.addWidget(detail)

    detail.show_movie(999)

    warning.assert_called_once_with(
        detail,
        "Movie not found",
        "Movie 999 was not found.",
    )
    critical.assert_not_called()

    assert not detail.isVisible()


def test_detail_window_shows_error_when_database_is_unavailable(app, messages):
    detail = MovieDetailWindow(BrokenService())
    detail.show_movie(1)

    assert messages == [("Could not load the movie", "The database is not available right now.")]
    assert not detail.isVisible()


def test_detail_window_loads_poster(app, service, tmp_path):
    from PyQt6.QtGui import QPixmap

    # Create a temporary image for testing.
    poster = tmp_path / "poster.png"
    image = QPixmap(100, 150)
    assert image.save(str(poster))

    detail = MovieDetailWindow(
        service,
        dataset_root=tmp_path,
    )

    movie = Movie(
        10,
        "Poster Test",
        2020,
        poster_path="poster.png",
    )

    detail._fill(movie)

    assert not detail.poster_label.pixmap().isNull()

    detail.close()


def test_detail_window_handles_missing_poster(app, service, tmp_path):
    detail = MovieDetailWindow(
        service,
        dataset_root=tmp_path,
    )

    movie = Movie(
        11,
        "Missing Poster",
        2020,
        poster_path="missing.jpg",
    )

    detail._fill(movie)

    assert detail.poster_label.text() == "No Poster"

    detail.close()


def test_detail_window_clears_previous_poster(app, service, tmp_path):
    from PyQt6.QtGui import QPixmap

    poster = tmp_path / "poster.png"
    image = QPixmap(100, 150)
    assert image.save(str(poster))

    detail = MovieDetailWindow(
        service,
        dataset_root=tmp_path,
    )

    first_movie = Movie(
        12,
        "First Movie",
        2020,
        poster_path="poster.png",
    )

    second_movie = Movie(
        13,
        "Second Movie",
        2021,
        poster_path=None,
    )

    detail._fill(first_movie)
    assert not detail.poster_label.pixmap().isNull()

    detail._fill(second_movie)
    assert detail.poster_label.text() == "No Poster"
    assert detail.poster_label.pixmap().isNull()

    detail.close()


# ---------- rating and watchlist integration (issue #22) ----------
# These use the real services and repositories on a temporary database,
# so they check the window, the logic layer and SQLite working together.


@pytest.fixture
def user_id(service, tmp_path):
    # Same file the service fixture created, plus a user to rate with.
    user = UserRepository(tmp_path / "test_movies.db").create_user("pablo", "hash", "salt")
    return user.user_id


def make_window(service, db_path, user_id):
    # Fresh repositories and services every time, like a new app session.
    detail = MovieDetailWindow(
        service,
        rating_service=RatingService(RatingRepository(db_path)),
        watchlist_service=WatchlistService(WatchlistRepository(db_path)),
    )
    detail.set_user(user_id)
    return detail


def pick_rating(detail, value):
    detail.rating_combo.setCurrentIndex(detail.rating_combo.findData(value))
    detail.rate_button.click()

def test_rating_choices_use_half_star_scale(app, service, tmp_path, user_id):
    detail = make_window(service, tmp_path / "test_movies.db", user_id)

    values = [detail.rating_combo.itemData(i) for i in range(detail.rating_combo.count())]
    assert values == [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0]

    detail.close()

def test_keyboard_rating_and_escape(app, service, tmp_path, user_id, qtbot):
    from PyQt6.QtCore import Qt

    detail = make_window(service, tmp_path / "test_movies.db", user_id)
    detail.show_movie(1)
    detail.rating_combo.setFocus()
    qtbot.keyClick(detail.rating_combo, Qt.Key.Key_5)
    qtbot.keyClick(detail.rating_combo, Qt.Key.Key_Return)
    assert detail.rating_combo.currentData() == 5.0
    qtbot.keyClick(detail.rating_combo, Qt.Key.Key_Tab)
    qtbot.keyClick(detail.rate_button, Qt.Key.Key_Return)
    assert RatingRepository(tmp_path / "test_movies.db").get_rating(
        user_id, 1
    ).rating == 5.0
    detail.setFocus()
    qtbot.keyClick(detail, Qt.Key.Key_Escape)
    assert not detail.isVisible()


def test_watchlist_accessible_name_tracks_add_remove_and_disabled_state(
    app, service, tmp_path, user_id
):
    detail = make_window(service, tmp_path / "test_movies.db", user_id)
    detail.show_movie(1)
    assert detail.watchlist_button.accessibleName() == "Add to Watchlist"
    detail._toggle_watchlist()
    assert detail.watchlist_button.accessibleName() == "Remove from Watchlist"
    detail._toggle_watchlist()
    assert detail.watchlist_button.accessibleName() == "Add to Watchlist"
    detail.set_user(None)
    assert not detail.watchlist_button.isEnabled()
    assert detail.watchlist_button.accessibleName() == "Add to Watchlist"
    detail.close()


def test_details_tab_and_shift_tab_traversal(app, service, tmp_path, user_id, qtbot):
    from PyQt6.QtCore import Qt

    detail = make_window(service, tmp_path / "test_movies.db", user_id)
    qtbot.addWidget(detail)
    detail.show_movie(1)
    detail.activateWindow()
    detail.rating_combo.setFocus(Qt.FocusReason.OtherFocusReason)
    qtbot.wait(50)
    qtbot.waitUntil(detail.rating_combo.hasFocus)
    qtbot.keyClick(detail.rating_combo, Qt.Key.Key_Tab)
    assert detail.rate_button.hasFocus()
    qtbot.keyClick(detail.rate_button, Qt.Key.Key_Backtab)
    assert detail.rating_combo.hasFocus()
    detail.set_user(None)
    detail.rating_combo.setFocus()
    qtbot.keyClick(detail.rating_combo, Qt.Key.Key_Tab)
    assert not detail.rate_button.hasFocus()
    assert not detail.watchlist_button.hasFocus()
    detail.close()


def test_details_buttons_and_similar_cards_are_keyboard_accessible(app, service, qtbot):
    from types import SimpleNamespace

    from PyQt6.QtCore import Qt

    class Similar:
        def get_similar_movies(self, movie_id, n):
            return [SimpleNamespace(movie=Movie(8, "Similar", 2020))]

    detail = MovieDetailWindow(service, recommendation_service=Similar())
    detail.show_movie(1)
    qtbot.waitUntil(lambda: len(detail.similar_navigator.cards) == 1)
    card = detail.similar_navigator.cards[0]
    detail.similar_navigator.focus_card(0)
    qtbot.waitUntil(card.hasFocus)
    selected = []
    card.movie_selected.connect(selected.append)
    qtbot.keyClick(card, Qt.Key.Key_Return)
    assert selected == [8]
    assert detail.rate_button.accessibleName() == "Rate movie"
    detail.wait_for_workers()
    detail.close()


def test_similar_carousel_uses_horizontal_keys_and_cleans_up_on_refresh(
    app, service, qtbot
):
    from types import SimpleNamespace

    from PyQt6.QtCore import Qt

    class Similar:
        def get_similar_movies(self, movie_id, n):
            return [
                SimpleNamespace(movie=Movie(movie_id * 10 + i, f"Similar {i}", 2020))
                for i in range(3)
            ]

    detail = MovieDetailWindow(service, recommendation_service=Similar())
    qtbot.addWidget(detail)
    detail.show_movie(1)
    qtbot.waitUntil(lambda: len(detail.similar_navigator.cards) == 3)
    first_cards = list(detail.similar_navigator.cards)
    assert detail.similar_navigator.orientation == "horizontal"
    detail.similar_navigator.focus_card(0)
    qtbot.keyClick(first_cards[0], Qt.Key.Key_Right)
    assert first_cards[1].hasFocus()
    qtbot.keyClick(first_cards[1], Qt.Key.Key_Left)
    assert first_cards[0].hasFocus()

    detail.show_movie(2)
    assert detail.similar_navigator.cards == []
    qtbot.waitUntil(lambda: len(detail.similar_navigator.cards) == 3)
    assert [card.movie.movie_id for card in detail.similar_navigator.cards] == [
        20, 21, 22
    ]
    detail.wait_for_workers()
    detail.close()

def test_controls_are_disabled_without_a_user(app, service, tmp_path, user_id, qtbot):
    from PyQt6.QtCore import Qt

    detail = make_window(service, tmp_path / "test_movies.db", user_id)
    detail.set_user(None)
    detail.show_movie(1)

    assert not detail.rate_button.isEnabled()
    assert not detail.watchlist_button.isEnabled()
    assert detail.user_rating_label.text() == "Log in to rate this movie."
    detail.rating_combo.setCurrentIndex(detail.rating_combo.findData(4.0))
    qtbot.keyClick(detail.rate_button, Qt.Key.Key_Return)
    qtbot.keyClick(detail.watchlist_button, Qt.Key.Key_Space)
    assert RatingRepository(tmp_path / "test_movies.db").get_rating(
        user_id, 1
    ) is None
    assert not WatchlistRepository(tmp_path / "test_movies.db").is_in_watchlist(
        user_id, 1
    )

    detail.close()


def test_user_can_submit_and_update_a_rating(app, service, tmp_path, user_id):
    db_path = tmp_path / "test_movies.db"
    detail = make_window(service, db_path, user_id)
    detail.show_movie(1)

    assert detail.user_rating_label.text() == "You haven't rated this movie yet."

    pick_rating(detail, 3.5)
    assert detail.user_rating_label.text() == "Your rating: 3.5 ★"

    # Rating the same movie again updates it instead of adding a second one.
    pick_rating(detail, 4.5)
    assert detail.user_rating_label.text() == "Your rating: 4.5 ★"
    assert RatingRepository(db_path).get_rating(user_id, 1).rating == 4.5

    detail.close()


def test_rating_without_a_choice_shows_a_warning(app, service, tmp_path, user_id, messages):
    detail = make_window(service, tmp_path / "test_movies.db", user_id)
    detail.show_movie(1)

    detail.rate_button.click()

    assert messages == [("No rating selected", "Choose a rating from 0.5 to 5.0 first.")]

    detail.close()


def test_user_can_add_and_remove_from_watchlist(app, service, tmp_path, user_id):
    db_path = tmp_path / "test_movies.db"
    detail = make_window(service, db_path, user_id)
    detail.show_movie(2)

    assert detail.watchlist_button.text() == "Add to Watchlist"

    detail.watchlist_button.click()
    assert detail.watchlist_button.text() == "Remove from Watchlist"
    assert WatchlistRepository(db_path).is_in_watchlist(user_id, 2)

    detail.watchlist_button.click()
    assert detail.watchlist_button.text() == "Add to Watchlist"
    assert not WatchlistRepository(db_path).is_in_watchlist(user_id, 2)

    detail.close()


def test_rating_and_watchlist_persist_in_a_new_session(app, service, tmp_path, user_id):
    db_path = tmp_path / "test_movies.db"

    first = make_window(service, db_path, user_id)
    first.show_movie(1)
    pick_rating(first, 4.0)
    first.watchlist_button.click()
    first.close()

    # Brand new window, services and repositories: nothing is shared in
    # memory, so the data can only come from the .db file. The full
    # two-process restart is covered in test_persistence_restart.py.
    second = make_window(service, db_path, user_id)
    second.show_movie(1)

    assert second.user_rating_label.text() == "Your rating: 4.0 ★"
    assert second.rating_combo.currentData() == 4.0
    assert second.watchlist_button.text() == "Remove from Watchlist"

    second.close()


def test_watchlist_state_updates_when_switching_users(
    app, service, tmp_path, user_id
):
    db_path = tmp_path / "test_movies.db"

    # Create a second user in the same database.
    second_user = UserRepository(db_path).create_user(
        "guillermo", "hash", "salt"
    )

    detail = make_window(service, db_path, user_id)
    detail.show_movie(1)

    # User A adds Toy Story to their watchlist.
    assert detail.watchlist_button.text() == "Add to Watchlist"

    detail.watchlist_button.click()

    assert detail.watchlist_button.text() == "Remove from Watchlist"
    assert WatchlistRepository(db_path).is_in_watchlist(user_id, 1)

    # User A logs out.
    detail.set_user(None)

    assert not detail.watchlist_button.isEnabled()
    assert detail.watchlist_button.text() == "Add to Watchlist"

    # User B logs in and opens the same movie.
    detail.set_user(second_user.user_id)
    detail.show_movie(1)

    assert detail.watchlist_button.isEnabled()
    assert detail.watchlist_button.text() == "Add to Watchlist"
    assert not WatchlistRepository(db_path).is_in_watchlist(
        second_user.user_id, 1
    )

    # User A logs back in.
    detail.set_user(user_id)
    detail.show_movie(1)

    assert detail.watchlist_button.text() == "Remove from Watchlist"
    assert WatchlistRepository(db_path).is_in_watchlist(user_id, 1)

    detail.close()

# ---------- similar movies integration (FR-10) ----------

def test_detail_window_without_recommendation_service(app, service):
    """Movie details remain available without recommendations."""
    detail = MovieDetailWindow(service)

    detail.show_movie(1)

    assert detail.title_label.text() == "Toy Story"
    assert detail.similar_status_label.text() == (
        "Similar movies are unavailable."
    )
    assert not detail.similar_scroll_area.isVisible()

    detail.close()

def test_similar_movies_load_into_carousel(app, service, qtbot):
    """The carousel displays six movies returned by the recommendation service."""
    from types import SimpleNamespace

    class FakeRecommendationService:
        def get_similar_movies(self, movie_id, n=6):
            movies = [
                Movie(100 + i, f"Similar Movie {i}", 2020)
                for i in range(n)
            ]
            return [SimpleNamespace(movie=movie) for movie in movies]

    detail = MovieDetailWindow(
        service,
        recommendation_service=FakeRecommendationService(),
    )

    try:
        detail.show_movie(1)

        # Wait for the background worker to deliver its results to Qt.
        qtbot.waitUntil(
            lambda: detail.similar_status_label.text() == "6 similar movie(s).",
            timeout=5000,
        )

        cards = [
            item.widget()
            for i in range(detail.similar_layout.count())
            if (item := detail.similar_layout.itemAt(i)).widget() is not None
        ]

        assert len(cards) == 6
        assert cards[0].movie.title == "Similar Movie 0"
        assert cards[-1].movie.title == "Similar Movie 5"

    finally:
        detail.wait_for_workers()
        detail.close()

def test_similar_movies_handles_empty_results(app, service, qtbot):
    """Display a helpful message when no similar movies are found."""

    class EmptyRecommendationService:
        def get_similar_movies(self, movie_id, n=6):
            return []

    detail = MovieDetailWindow(
        service,
        recommendation_service=EmptyRecommendationService(),
    )

    try:
        detail.show_movie(1)

        qtbot.waitUntil(
            lambda: detail.similar_status_label.text()
            == "No similar movies found.",
            timeout=5000,
        )

        assert detail.similar_layout.count() == 0
        assert detail.title_label.text() == "Toy Story"

    finally:
        detail.wait_for_workers()
        detail.close()

def test_similar_movies_handles_service_error(app, service, qtbot):
    """Show an error without crashing the movie details window."""

    class FailingRecommendationService:
        def get_similar_movies(self, movie_id, n=6):
            raise RuntimeError("Recommendation service unavailable")

    detail = MovieDetailWindow(
        service,
        recommendation_service=FailingRecommendationService(),
    )

    try:
        detail.show_movie(1)

        qtbot.waitUntil(
            lambda: "Unable to load similar movies:"
            in detail.similar_status_label.text(),
            timeout=5000,
        )

        assert (
            detail.similar_status_label.text()
            == "Unable to load similar movies: Recommendation service unavailable"
        )
        assert detail.similar_layout.count() == 0
        assert detail.title_label.text() == "Toy Story"

    finally:
        detail.wait_for_workers()
        detail.close()

def test_similar_movies_ignores_stale_results(app, service):
    """Recommendations from an older movie request must be ignored."""
    from types import SimpleNamespace

    detail = MovieDetailWindow(service)

    try:
        detail.show_movie(1)
        old_request_id = detail._similar_request_id

        # Switch to another movie.
        detail.show_movie(2)

        # Simulate a delayed result from the previous request.
        old_results = [
            SimpleNamespace(
                movie=Movie(100, "Outdated Recommendation", 2020)
            )
        ]

        detail._show_similar_movies(old_request_id, old_results)

        assert detail.title_label.text() == "Jumanji"
        assert detail.similar_layout.count() == 0
        assert detail.similar_status_label.text() == (
            "Similar movies are unavailable."
        )

    finally:
        detail.close()


def test_similar_movies_ignores_stale_errors(app, service):
    """An outdated request must not overwrite the current status."""
    detail = MovieDetailWindow(service)

    try:
        detail.show_movie(1)
        old_request_id = detail._similar_request_id

        detail.show_movie(2)

        # Simulate an error from the first movie's request.
        detail._show_similar_error(
            old_request_id,
            "Old request failed",
        )

        assert detail.title_label.text() == "Jumanji"
        assert detail.similar_status_label.text() == (
            "Similar movies are unavailable."
        )

    finally:
        detail.close()


def test_clicking_similar_movie_opens_its_details(
    app, service, qtbot
):
    """Clicking a recommendation navigates to the selected movie."""
    from types import SimpleNamespace

    from PyQt6.QtCore import Qt

    from src.ui.movie_card import MovieCard

    class FakeRecommendationService:
        def get_similar_movies(self, movie_id, n=6):
            if movie_id == 1:
                return [
                    SimpleNamespace(
                        movie=Movie(2, "Jumanji", 1995)
                    )
                ]
            return []

    detail = MovieDetailWindow(
        service,
        recommendation_service=FakeRecommendationService(),
    )

    try:
        detail.show_movie(1)

        qtbot.waitUntil(
            lambda: detail.similar_status_label.text()
            == "1 similar movie(s).",
            timeout=5000,
        )

        cards = detail.similar_container.findChildren(MovieCard)

        assert len(cards) == 1
        assert cards[0].movie.movie_id == 2

        # Simulate clicking the recommendation card.
        qtbot.mouseClick(
            cards[0],
            Qt.MouseButton.LeftButton,
        )

        assert detail.title_label.text() == "Jumanji"
        assert detail._movie_id == 2

        qtbot.waitUntil(
            lambda: detail.similar_status_label.text()
            == "No similar movies found.",
            timeout=5000,
        )

    finally:
        detail.wait_for_workers()
        detail.close()


def test_carousel_scrolls_with_mouse_wheel(
    app, service, qtbot
):
    """Mouse-wheel input over the carousel scrolls horizontally."""
    from types import SimpleNamespace

    from PyQt6.QtCore import QPoint, QPointF, Qt
    from PyQt6.QtGui import QWheelEvent

    class FakeRecommendationService:
        def get_similar_movies(self, movie_id, n=6):
            return [
                SimpleNamespace(
                    movie=Movie(
                        100 + i,
                        f"Similar Movie {i}",
                        2020,
                    )
                )
                for i in range(n)
            ]

    detail = MovieDetailWindow(
        service,
        recommendation_service=FakeRecommendationService(),
    )

    try:
        detail.resize(900, 700)
        detail.show_movie(1)

        qtbot.waitUntil(
            lambda: detail.similar_status_label.text()
            == "6 similar movie(s).",
            timeout=5000,
        )

        scrollbar = (
            detail.similar_scroll_area.horizontalScrollBar()
        )

        qtbot.waitUntil(
            lambda: scrollbar.maximum() > 0,
            timeout=5000,
        )

        # Begin at the leftmost position.
        scrollbar.setValue(0)

        viewport = detail.similar_scroll_area.viewport()

        # Simulate scrolling down while hovering over
        # the carousel rather than its scrollbar.
        wheel_event = QWheelEvent(
            QPointF(100, 100),
            QPointF(100, 100),
            QPoint(0, 0),
            QPoint(0, -120),
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
            Qt.ScrollPhase.ScrollUpdate,
            False,
        )

        app.sendEvent(viewport, wheel_event)

        assert scrollbar.value() > 0

    finally:
        detail.wait_for_workers()
        detail.close()

def test_carousel_scrolls_when_wheel_is_over_movie_card(
    app, service, qtbot
):
    """Mouse-wheel input over a movie card scrolls the carousel."""
    from types import SimpleNamespace

    from PyQt6.QtCore import QPoint, QPointF, Qt
    from PyQt6.QtGui import QWheelEvent

    from src.ui.movie_card import MovieCard

    class FakeRecommendationService:
        def get_similar_movies(self, movie_id, n=6):
            return [
                SimpleNamespace(
                    movie=Movie(
                        100 + i,
                        f"Similar Movie {i}",
                        2020,
                    )
                )
                for i in range(n)
            ]

    detail = MovieDetailWindow(
        service,
        recommendation_service=FakeRecommendationService(),
    )

    try:
        detail.resize(900, 700)
        detail.show_movie(1)

        qtbot.waitUntil(
            lambda: detail.similar_status_label.text()
            == "6 similar movie(s).",
            timeout=5000,
        )

        scrollbar = detail.similar_scroll_area.horizontalScrollBar()

        qtbot.waitUntil(
            lambda: scrollbar.maximum() > 0,
            timeout=5000,
        )

        cards = detail.similar_container.findChildren(MovieCard)

        assert len(cards) == 6

        # Start at the leftmost position.
        scrollbar.setValue(0)

        # Target the movie card itself, not the scroll area's viewport.
        card = cards[0]
        local_pos = QPoint(20, 20)
        global_pos = card.mapToGlobal(local_pos)

        wheel_event = QWheelEvent(
            QPointF(local_pos),
            QPointF(global_pos),
            QPoint(0, 0),
            QPoint(0, -120),
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
            Qt.ScrollPhase.ScrollUpdate,
            False,
        )

        app.sendEvent(card, wheel_event)

        # The event should propagate to the horizontal scroll area.
        assert scrollbar.value() > 0

    finally:
        detail.wait_for_workers()
        detail.close()


# ---------- service exception boundary tests ----------


@pytest.fixture
def error_window(app, service, qtbot, monkeypatch):
    ratings = Mock(spec=RatingService)
    watchlist = Mock(spec=WatchlistService)

    ratings.get_rating.return_value = None
    watchlist.is_in_watchlist.return_value = False

    critical = Mock()
    warning = Mock()

    monkeypatch.setattr(
        QtWidgets.QMessageBox, "critical", critical
    )
    monkeypatch.setattr(
        QtWidgets.QMessageBox, "warning", warning
    )

    detail = MovieDetailWindow(
        service,
        rating_service=ratings,
        watchlist_service=watchlist,
    )

    qtbot.addWidget(detail)
    detail.set_user(1)
    detail.show_movie(1)

    # Verify that initial loading succeeded.
    critical.assert_not_called()
    warning.assert_not_called()

    # Isolate subsequent operations from initial loading.
    ratings.reset_mock()
    watchlist.reset_mock()

    yield detail, ratings, watchlist, critical, warning

    detail.close()

def test_detail_handles_current_rating_load_failure(error_window):
    detail, ratings, watchlist, critical, warning = error_window

    ratings.get_rating.side_effect = ServiceError(
        "Rating storage unavailable."
    )

    detail._refresh_user_controls()

    ratings.get_rating.assert_called_once_with(1, 1)
    watchlist.is_in_watchlist.assert_not_called()

    critical.assert_called_once_with(
        detail,
        "Could not load your data",
        "Rating storage unavailable.",
    )
    warning.assert_not_called()


def test_detail_handles_watchlist_state_load_failure(error_window):
    detail, ratings, watchlist, critical, warning = error_window

    watchlist.is_in_watchlist.side_effect = ServiceError(
        "Watchlist storage unavailable."
    )

    detail._refresh_user_controls()

    ratings.get_rating.assert_called_once_with(1, 1)
    watchlist.is_in_watchlist.assert_called_once_with(1, 1)

    critical.assert_called_once_with(
        detail,
        "Could not load your data",
        "Watchlist storage unavailable.",
    )
    warning.assert_not_called()


def test_detail_handles_rating_save_failure(error_window):
    detail, ratings, _watchlist, critical, warning = error_window

    ratings.rate_movie.side_effect = ServiceError(
        "Unable to save rating."
    )
    previous_label = detail.user_rating_label.text()

    pick_rating(detail, 3.5)

    ratings.rate_movie.assert_called_once_with(1, 1, 3.5)
    ratings.get_rating.assert_not_called()

    critical.assert_called_once_with(
        detail,
        "Could not save your rating",
        "Unable to save rating.",
    )
    warning.assert_not_called()
    assert detail.user_rating_label.text() == previous_label


def test_detail_handles_rating_refresh_failure_after_save(error_window):
    detail, ratings, _watchlist, critical, warning = error_window

    ratings.get_rating.side_effect = ServiceError(
        "Unable to refresh rating."
    )
    previous_label = detail.user_rating_label.text()

    pick_rating(detail, 4.5)

    ratings.rate_movie.assert_called_once_with(1, 1, 4.5)
    ratings.get_rating.assert_called_once_with(1, 1)
    assert ratings.method_calls == [
        call.rate_movie(1, 1, 4.5),
        call.get_rating(1, 1),
    ]

    critical.assert_called_once_with(
        detail,
        "Could not load your data",
        "Unable to refresh rating.",
    )
    warning.assert_not_called()
    assert detail.user_rating_label.text() == previous_label


def test_detail_handles_watchlist_toggle_failure(error_window):
    detail, _ratings, watchlist, critical, warning = error_window

    watchlist.toggle.side_effect = ServiceError(
        "Unable to update watchlist."
    )
    previous_text = detail.watchlist_button.text()

    detail.watchlist_button.click()

    watchlist.toggle.assert_called_once_with(1, 1)
    watchlist.is_in_watchlist.assert_not_called()

    critical.assert_called_once_with(
        detail,
        "Could not update your watchlist",
        "Unable to update watchlist.",
    )
    warning.assert_not_called()
    assert detail.watchlist_button.text() == previous_text
    assert detail.watchlist_button.accessibleName() == previous_text


def test_detail_handles_watchlist_refresh_failure_after_toggle(
    error_window
):
    detail, _ratings, watchlist, critical, warning = error_window

    watchlist.toggle.return_value = True
    watchlist.is_in_watchlist.side_effect = ServiceError(
        "Unable to refresh watchlist."
    )
    previous_text = detail.watchlist_button.text()

    detail.watchlist_button.click()

    watchlist.toggle.assert_called_once_with(1, 1)
    watchlist.is_in_watchlist.assert_called_once_with(1, 1)
    assert watchlist.method_calls == [
        call.toggle(1, 1),
        call.is_in_watchlist(1, 1),
    ]

    critical.assert_called_once_with(
        detail,
        "Could not update your watchlist",
        "Unable to refresh watchlist.",
    )
    warning.assert_not_called()
    assert detail.watchlist_button.text() == previous_text
    assert detail.watchlist_button.accessibleName() == previous_text


def test_detail_window_hides_excluded_genres(app, tmp_path):
    # Arrange
    path = tmp_path / "test_movies.db"
    get_connection(str(path)).close()
    repository = MovieRepository(path)
    repository.save_movie(Movie(
        3, "The Dark Knight", 2008, rating_count=900,
        genres=["Action", "Crime", "Drama", "IMAX"]))
    detail = MovieDetailWindow(CatalogService(repository))

    # Act
    detail.show_movie(3)

    # Assert
    assert detail.genres_label.text() == "Genres: Action, Crime, Drama"

    detail.close()
