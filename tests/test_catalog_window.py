
import pytest

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QLabel

from src.models.movie import Movie
from src.ui.catalog_window import CatalogWindow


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
    window = CatalogWindow(repository)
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
