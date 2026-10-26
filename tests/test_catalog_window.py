import pytest

from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import QApplication, QLabel

from src.models.movie import Movie
from src.ui.catalog_window import CatalogWindow
from src.ui.movie_card import MovieCard
from src.services.catalog_service import CatalogService # For catalog testing


@pytest.fixture(scope="module")
def app():
    application = QApplication.instance()
    if application is None:
        application = QApplication([])
    return application


class FakeMovieRepository:
    def __init__(self):
        self.movies = [
            Movie(
                movie_id=1,
                title="The Matrix",
                release_year=1999,
                genres=["Action", "Sci-Fi"],
                avg_rating=4.5,
            ),
            Movie(
                movie_id=2,
                title="Toy Story",
                release_year=1995,
                genres=["Animation", "Comedy"],
                avg_rating=4.2,
            ),
        ]

    def get_all_genres(self):
        return ["Action", "Animation", "Comedy", "Sci-Fi"]

    def search_movies(
        self, title=None, genre=None, limit=50, offset=0
    ):
        results = self.movies

        if title:
            results = [
                movie for movie in results
                if title.lower() in movie.title.lower()
            ]

        if genre:
            results = [
                movie for movie in results
                if genre in movie.genres
            ]

        return results[offset:offset + limit]


@pytest.fixture
def catalog(app):
    repository = FakeMovieRepository()
    window = CatalogWindow(CatalogService(repository))
    yield window
    window.close()


def test_catalog_loads_movies(catalog):
    assert catalog.status_label.text() == "Showing 2 movie(s)."
    assert catalog.results_layout.count() == 3


def test_search_by_title(catalog):
    catalog.search_input.setText("Matrix")
    catalog.search_button.click()

    assert catalog.status_label.text() == "Showing 1 movie(s)."


def test_filter_by_genre(catalog):
    index = catalog.genre_filter.findText("Animation")
    catalog.genre_filter.setCurrentIndex(index)
    catalog.search_button.click()

    assert catalog.status_label.text() == "Showing 1 movie(s)."


def test_combined_title_and_genre(catalog):
    catalog.search_input.setText("Matrix")

    index = catalog.genre_filter.findText("Sci-Fi")
    catalog.genre_filter.setCurrentIndex(index)

    catalog.search_button.click()

    assert catalog.status_label.text() == "Showing 1 movie(s)."


def test_no_results(catalog):
    catalog.search_input.setText("Nonexistent Movie")
    catalog.search_button.click()

    assert catalog.status_label.text() == "No movies found."


def test_genres_loaded(catalog):
    assert catalog.genre_filter.count() == 5
    assert catalog.genre_filter.itemText(0) == "All Genres"

def test_movie_card_displays_information(catalog):
    card = catalog.results_layout.itemAt(0).widget()

    labels = card.findChildren(QLabel)
    displayed_text = " ".join(label.text() for label in labels)

    assert "The Matrix" in displayed_text
    assert "1999" in displayed_text
    assert "Action, Sci-Fi" in displayed_text
    assert "4.5" in displayed_text


def test_next_page(catalog):
    catalog.page_size = 1
    catalog.new_search()

    assert catalog.page_label.text() == "Page 1"
    assert catalog.next_button.isEnabled()

    catalog.next_button.click()

    assert catalog.current_page == 1
    assert catalog.page_label.text() == "Page 2"
    assert catalog.previous_button.isEnabled()


def test_previous_page(catalog):
    catalog.page_size = 1
    catalog.new_search()

    catalog.next_button.click()
    catalog.previous_button.click()

    assert catalog.current_page == 0
    assert catalog.page_label.text() == "Page 1"
    assert not catalog.previous_button.isEnabled()


def test_new_search_resets_pagination(catalog):
    catalog.page_size = 1
    catalog.new_search()

    catalog.next_button.click()
    assert catalog.current_page == 1

    catalog.search_input.setText("Matrix")
    catalog.search_button.click()

    assert catalog.current_page == 0
    assert catalog.page_label.text() == "Page 1"
    assert catalog.status_label.text() == "Showing 1 movie(s)."

def test_clearing_search_restores_catalog(catalog):
    # Search for a specific movie.
    catalog.search_input.setText("Matrix")
    catalog.search_button.click()

    assert catalog.status_label.text() == "Showing 1 movie(s)."

    # Clear the search without pressing Enter or Search.
    catalog.search_input.clear()

    # The full catalog should automatically reappear.
    assert catalog.status_label.text() == "Showing 2 movie(s)."
    assert catalog.current_page == 0
    assert catalog.results_layout.count() == 3

def test_movie_card_loads_poster_from_dataset_root(app, tmp_path):
    # Create a temporary poster directory.
    poster_directory = tmp_path / "assets" / "posters"
    poster_directory.mkdir(parents=True)

    # Create a small image for testing.
    poster_file = poster_directory / "1.png"

    image = QImage(20, 30, QImage.Format.Format_RGB32)
    image.fill(Qt.GlobalColor.blue)

    assert image.save(str(poster_file))

    # Create a movie referencing the relative poster path.
    movie = Movie(
        movie_id=1,
        title="Test Movie",
        poster_path="assets/posters/1.png",
    )

    # Construct the card with the temporary dataset directory.
    card = MovieCard(movie, dataset_root=tmp_path)

    # Verify the poster loaded successfully.
    assert card.poster_label.pixmap() is not None
    assert not card.poster_label.pixmap().isNull()

    card.close()


def test_movie_card_click_emits_selected_movie_id(qtbot):
    from PyQt6.QtCore import Qt, QPoint
    from PyQt6.QtTest import QTest

    from src.models.movie import Movie
    from src.ui.movie_card import MovieCard

    movie = Movie(
        movie_id=42,
        title="Test Movie",
        release_year=2020,
    )

    card = MovieCard(movie)
    qtbot.addWidget(card)
    card.show()

    # Record the IDs emitted by the movie card.
    selected_ids = []
    card.movie_selected.connect(selected_ids.append)

    # Click directly on the movie title.
    title_label = next(
        label
        for label in card.findChildren(QLabel)
        if label.text() == "Test Movie"
    )

    QTest.mouseClick(
        title_label,
        Qt.MouseButton.LeftButton,
        pos=title_label.rect().center(),
    )

    assert selected_ids == [42]
