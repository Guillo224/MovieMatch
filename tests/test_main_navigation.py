import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PyQt6.QtWidgets import QApplication

from src.ui.catalog_window import CatalogWindow
from src.ui.account_window import AccountWindow
from src.services.catalog_service import CatalogService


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

    window = AccountWindow(auth_service=None, user=FakeUser())

    received = []
    window.back_to_catalog.connect(lambda: received.append(True))

    window.catalog_button.click()

    assert received == [True]

    window.close()


def test_account_logout_emits_signal(app):
    class FakeUser:
        username = "testuser"
        user_id = 1

    window = AccountWindow(auth_service=None, user=FakeUser())

    received = []
    window.logout_requested.connect(lambda: received.append(True))

    window.logout_button.click()

    assert received == [True]

    window.close()
