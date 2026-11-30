import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import QApplication, QLabel

from src.models.movie import Movie
from src.services.catalog_service import CatalogService  # For catalog testing
from src.ui.catalog_window import CatalogWindow
from src.ui.movie_card import MovieCard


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
    from PyQt6.QtTest import QTest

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

@pytest.fixture
def keyboard_catalog(qtbot, tmp_path):
    repository = FakeMovieRepository()

    window = CatalogWindow(
        CatalogService(repository),
        dataset_root=tmp_path,
    )

    qtbot.addWidget(window)

    window.show()
    window.activateWindow()

    window.search_input.setFocus()

    qtbot.waitUntil(
        lambda: window.search_input.hasFocus(),
        timeout=2000,
    )

    return window


def test_catalog_search_accessible_name(keyboard_catalog):
    assert (
        keyboard_catalog.search_input.accessibleName()
        == "Search movies by title"
    )


def test_catalog_genre_accessible_name(keyboard_catalog):
    assert (
        keyboard_catalog.genre_filter.accessibleName()
        == "Filter movies by genre"
    )


def test_ctrl_f_focuses_search(keyboard_catalog, qtbot):
    window = keyboard_catalog

    window.account_button.setFocus()
    assert window.account_button.hasFocus()

    qtbot.keyClick(
        window.account_button,
        Qt.Key.Key_F,
        modifier=Qt.KeyboardModifier.ControlModifier,
    )

    qtbot.waitUntil(
        lambda: window.search_input.hasFocus(),
        timeout=1000,
    )


def test_ctrl_f_selects_search_text(keyboard_catalog, qtbot):
    window = keyboard_catalog

    window.search_input.setText("Matrix")
    window.account_button.setFocus()

    qtbot.keyClick(
        window.account_button,
        Qt.Key.Key_F,
        modifier=Qt.KeyboardModifier.ControlModifier,
    )

    qtbot.waitUntil(
        lambda: window.search_input.hasFocus(),
        timeout=1000,
    )

    assert window.search_input.selectedText() == "Matrix"


@pytest.mark.parametrize(
    "key",
    [
        Qt.Key.Key_Return,
        Qt.Key.Key_Enter,
    ],
)
def test_keyboard_search_submission(
    keyboard_catalog,
    qtbot,
    key,
):
    window = keyboard_catalog

    window.search_input.setText("Matrix")

    qtbot.keyClick(window.search_input, key)

    assert window.status_label.text() == "Showing 1 movie(s)."
    assert len(window.movie_navigator.cards) == 1

    assert (
        window.movie_navigator.cards[0].accessibleName()
        == "The Matrix"
    )


@pytest.mark.parametrize(
    "key",
    [
        Qt.Key.Key_Return,
        Qt.Key.Key_Enter,
        Qt.Key.Key_Space,
    ],
)
def test_keyboard_search_button(
    keyboard_catalog,
    qtbot,
    key,
):
    window = keyboard_catalog

    window.search_input.setText("Toy Story")

    qtbot.keyClick(window.search_button, key)

    assert window.status_label.text() == "Showing 1 movie(s)."

    assert (
        window.movie_navigator.cards[0].accessibleName()
        == "Toy Story"
    )


@pytest.mark.parametrize(
    "button_name,signal_name",
    [
        ("account_button", "open_account"),
        ("recommendations_button", "open_recommendations"),
    ],
)
@pytest.mark.parametrize(
    "key",
    [
        Qt.Key.Key_Return,
        Qt.Key.Key_Enter,
        Qt.Key.Key_Space,
    ],
)
def test_keyboard_catalog_navigation(
    keyboard_catalog,
    qtbot,
    button_name,
    signal_name,
    key,
):
    window = keyboard_catalog

    button = getattr(window, button_name)
    signal = getattr(window, signal_name)

    with qtbot.waitSignal(signal, timeout=1000):
        qtbot.keyClick(button, key)


def test_initial_cards_registered(keyboard_catalog):
    window = keyboard_catalog

    cards = window.movie_navigator.cards

    assert len(cards) == 2

    assert cards[0] is window.results_layout.itemAt(0).widget()
    assert cards[1] is window.results_layout.itemAt(1).widget()

    assert cards[0].accessibleName() == "The Matrix"
    assert cards[1].accessibleName() == "Toy Story"


def test_navigator_updated_after_search(keyboard_catalog):
    window = keyboard_catalog

    old_cards = list(window.movie_navigator.cards)

    window.search_input.setText("Matrix")
    window.new_search()

    new_cards = window.movie_navigator.cards

    assert len(new_cards) == 1
    assert new_cards[0].accessibleName() == "The Matrix"

    assert all(
        card not in old_cards
        for card in new_cards
    )


def test_navigator_updated_after_genre_filter(keyboard_catalog):
    window = keyboard_catalog

    index = window.genre_filter.findText("Animation")
    window.genre_filter.setCurrentIndex(index)

    assert len(window.movie_navigator.cards) == 1

    assert (
        window.movie_navigator.cards[0].accessibleName()
        == "Toy Story"
    )


def test_navigator_cleared_when_no_results(keyboard_catalog):
    window = keyboard_catalog

    window.search_input.setText("Nonexistent Movie")
    window.new_search()

    assert window.movie_navigator.cards == []
    assert window.status_label.text() == "No movies found."

    window.movie_navigator.focus_card(0)


def test_navigator_restored_after_clearing_search(
    keyboard_catalog,
):
    window = keyboard_catalog

    window.search_input.setText("Matrix")
    window.new_search()

    assert len(window.movie_navigator.cards) == 1

    window.search_input.clear()

    assert len(window.movie_navigator.cards) == 2

    assert [
        card.accessibleName()
        for card in window.movie_navigator.cards
    ] == ["The Matrix", "Toy Story"]


@pytest.mark.parametrize(
    "key",
    [
        Qt.Key.Key_Return,
        Qt.Key.Key_Enter,
        Qt.Key.Key_Space,
    ],
)
def test_keyboard_pagination(
    keyboard_catalog,
    qtbot,
    key,
):
    window = keyboard_catalog

    window.page_size = 1
    window.new_search()

    assert window.current_page == 0
    assert len(window.movie_navigator.cards) == 1

    assert (
        window.movie_navigator.cards[0].accessibleName()
        == "The Matrix"
    )

    qtbot.keyClick(window.next_button, key)

    assert window.current_page == 1
    assert window.page_label.text() == "Page 2"
    assert len(window.movie_navigator.cards) == 1

    assert (
        window.movie_navigator.cards[0].accessibleName()
        == "Toy Story"
    )

    qtbot.keyClick(window.previous_button, key)

    assert window.current_page == 0
    assert window.page_label.text() == "Page 1"

    assert (
        window.movie_navigator.cards[0].accessibleName()
        == "The Matrix"
    )


def test_catalog_directional_navigation(
    keyboard_catalog,
    qtbot,
):
    window = keyboard_catalog

    first_card, second_card = window.movie_navigator.cards

    first_card.setFocus()

    qtbot.waitUntil(
        lambda: first_card.hasFocus(),
        timeout=2000,
    )

    qtbot.keyClick(first_card, Qt.Key.Key_Down)
    assert second_card.hasFocus()

    qtbot.keyClick(second_card, Qt.Key.Key_Up)
    assert first_card.hasFocus()


@pytest.mark.parametrize(
    "key",
    [
        Qt.Key.Key_Return,
        Qt.Key.Key_Enter,
        Qt.Key.Key_Space,
    ],
)
def test_catalog_keyboard_movie_selection(
    keyboard_catalog,
    qtbot,
    key,
):
    window = keyboard_catalog

    card = window.movie_navigator.cards[1]
    card.setFocus()

    with qtbot.waitSignal(
        window.movie_selected,
        timeout=1000,
    ) as blocker:
        qtbot.keyClick(card, key)

    assert blocker.args == [2]


def test_navigator_updated_after_catalog_reset(
    keyboard_catalog,
):
    window = keyboard_catalog

    window.search_input.setText("Matrix")
    window.new_search()

    assert len(window.movie_navigator.cards) == 1

    window.reset_catalog()

    assert window.search_input.text() == ""
    assert window.genre_filter.currentIndex() == 0
    assert window.current_page == 0
    assert len(window.movie_navigator.cards) == 2


# ---------- Complete Onboarding (issue #39) ----------

def test_complete_onboarding_hidden_by_default(keyboard_catalog):
    assert not keyboard_catalog.onboarding_button.isVisible()


def test_complete_onboarding_follows_onboarding_state(keyboard_catalog):
    # Arrange
    window = keyboard_catalog

    # Act / Assert
    window.set_onboarding_pending(True)
    assert window.onboarding_button.isVisible()

    window.set_onboarding_pending(False)
    assert not window.onboarding_button.isVisible()


@pytest.mark.parametrize(
    "key",
    [Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space],
)
def test_complete_onboarding_emits_resume_signal(
    keyboard_catalog, qtbot, key
):
    # Arrange
    window = keyboard_catalog
    window.set_onboarding_pending(True)
    window.onboarding_button.setFocus()

    # Act / Assert
    with qtbot.waitSignal(window.resume_onboarding, timeout=1000):
        qtbot.keyClick(window.onboarding_button, key)


def test_genre_filter_hides_excluded_genres(app):
    # Arrange
    repository = FakeMovieRepository()
    repository.get_all_genres = lambda: [
        "(no genres listed)", "Action", "IMAX", "Sci-Fi"
    ]

    # Act
    window = CatalogWindow(CatalogService(repository))
    items = [
        window.genre_filter.itemText(index)
        for index in range(window.genre_filter.count())
    ]
    window.close()

    # Assert
    assert items == ["All Genres", "Action", "Sci-Fi"]
