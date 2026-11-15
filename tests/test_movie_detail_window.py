# GUI tests for the Movie detail window (issues #12 and #22).
# The Catalog window from main has its own tests in test_catalog_window.py.

import os

# "offscreen" lets Qt build windows without a real screen, so these tests
# also run in the GitLab CI. Must be set before Qt starts.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

# Skip this file instead of failing if PyQt6 can't load on a machine.
QtWidgets = pytest.importorskip("PyQt6.QtWidgets")

from db.db_init import get_connection
from src.database.errors import DatabaseConnectionError
from src.database.movie_repository import MovieRepository
from src.database.rating_repository import RatingRepository
from src.database.user_repository import UserRepository
from src.database.watchlist_repository import WatchlistRepository
from src.models.movie import Movie
from src.services.catalog_service import CatalogService
from src.services.rating_service import RatingService
from src.services.watchlist_service import WatchlistService
from src.ui.movie_detail_window import MovieDetailWindow, RATING_CHOICES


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
        raise DatabaseConnectionError("The database is not available right now.")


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


def test_detail_window_warns_when_movie_does_not_exist(app, service, messages):
    detail = MovieDetailWindow(service)
    detail.show_movie(999)

    assert messages == [("Movie not found", "Movie 999 was not found.")]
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
    assert values == RATING_CHOICES
    assert values == [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0]

    detail.close()


def test_controls_are_disabled_without_a_user(app, service, tmp_path, user_id):
    detail = make_window(service, tmp_path / "test_movies.db", user_id)
    detail.set_user(None)
    detail.show_movie(1)

    assert not detail.rate_button.isEnabled()
    assert not detail.watchlist_button.isEnabled()
    assert detail.user_rating_label.text() == "Log in to rate this movie."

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