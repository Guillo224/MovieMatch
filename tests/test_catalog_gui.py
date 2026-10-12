# GUI tests for the Catalog and Movie detail windows (issue #12).
# They check that the windows receive correctly structured Movie data
# without anyone having to open the app and look at it.

import os

# "offscreen" lets Qt build the windows without a real screen, so these
# tests also run in the GitLab CI. Must be set before Qt starts.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

# If PyQt6 can't load on a machine (for example a CI image without the
# graphics libraries), skip this file instead of failing the whole suite.
QtWidgets = pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtCore import Qt

from db.db_init import get_connection
from src.database.movie_repository import MovieRepository
from src.models.movie import Movie
from src.services.catalog_service import CatalogService
from src.ui.catalog_window import CatalogWindow
from src.ui.movie_detail_window import MovieDetailWindow


@pytest.fixture(scope="module")
def app():
    # Qt needs exactly one QApplication before any window is created.
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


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


# ---------- catalog window ----------

def test_catalog_rows_show_movies_and_keep_their_ids(app, service):
    window = CatalogWindow(service)
    rows = [window.results_list.item(i) for i in range(window.results_list.count())]

    assert [row.text() for row in rows] == [
        "Toy Story (1995)  ★ 3.9",
        "Jumanji (1995)  ★ 3.3",
    ]
    assert [row.data(Qt.ItemDataRole.UserRole) for row in rows] == [1, 2]


def test_opening_a_row_sends_its_movie_id(app, service):
    window = CatalogWindow(service)
    received = []
    window.movie_selected.connect(received.append)

    # Same signal Qt fires on double-click or Enter.
    window.results_list.itemActivated.emit(window.results_list.item(0))

    assert received == [1]


# ---------- detail window ----------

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