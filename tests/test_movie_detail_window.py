# GUI tests for the Movie detail window (issue #12).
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
from src.models.movie import Movie
from src.services.catalog_service import CatalogService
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
