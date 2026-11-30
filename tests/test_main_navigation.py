import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from unittest.mock import Mock

import pytest
from PyQt6.QtWidgets import QApplication, QLineEdit

from src.services.catalog_service import CatalogService
from src.ui.account_window import AccountWindow
from src.ui.catalog_window import CatalogWindow


@pytest.fixture(scope="module")
def app():
    application = QApplication.instance()
    if application is None:
        application = QApplication([])
    return application


def test_catalog_account_button_emits_signal(app, tmp_path, monkeypatch):
    class FakeMovieRepository:
        def get_all_genres(self):
            return []

        def search_movies(self, **kwargs):
            return []

    window = CatalogWindow(CatalogService(FakeMovieRepository()), dataset_root=tmp_path)

    received = []
    window.open_account.connect(lambda: received.append(True))

    window.account_button.click()

    assert received == [True]

    recommendations = []
    window.open_recommendations.connect(lambda: recommendations.append(True))
    window.recommendations_button.click()
    assert recommendations == [True]

    window.close()


def test_account_back_to_catalog_emits_signal(app):
    class FakeUser:
        username = "testuser"
        user_id = 1

    window = AccountWindow(
        auth_service=None,
        user=FakeUser(),
        watchlist_service=Mock(),
    )
    received = []
    window.back_to_catalog.connect(lambda: received.append(True))

    window.catalog_button.click()

    assert received == [True]

    window.close()


def test_account_logout_emits_signal(app):
    class FakeUser:
        username = "testuser"
        user_id = 1

    window = AccountWindow(
        auth_service=None,
        user=FakeUser(),
        watchlist_service=Mock(),
    )

    received = []
    window.logout_requested.connect(lambda: received.append(True))

    window.logout_button.click()

    assert received == [True]

    window.close()

@pytest.mark.parametrize("button_name, signal_name", [
    ("catalog_button", "back_to_catalog"),
    ("logout_button", "logout_requested"),
    ("watchlist_button", "open_watchlist"),
])
def test_account_password_cleared_on_navigation(
    qtbot,
    button_name,
    signal_name,
):
    class FakeUser:
        username = "testuser"
        user_id = 1

    window = AccountWindow(
        auth_service=Mock(),
        user=FakeUser(),
        watchlist_service=Mock(),
    )

    qtbot.addWidget(window)

    signal = getattr(window, signal_name)
    button = getattr(window, button_name)

    signal.connect(window.hide)

    window.show()

    window.password_input.setText("password123")
    window.password_input.toggle_button.setChecked(True)

    button.click()

    assert not window.isVisible()
    assert window.password_input.text() == ""
    assert (
        window.password_input.input.echoMode()
        == QLineEdit.EchoMode.Password
    )
    assert window.password_input.toggle_button.text() == "Show"