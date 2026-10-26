import os
import sys
from pathlib import Path

from PyQt6.QtWidgets import QApplication

from src.database.user_repository import UserRepository
from src.database.movie_repository import MovieRepository
from src.database.favorite_genre_repository import FavoriteGenreRepository
from src.database.rating_repository import RatingRepository
from src.database.watchlist_repository import WatchlistRepository

from src.services.auth_service import AuthService
from src.services.catalog_service import CatalogService
from src.services.rating_service import RatingService
from src.services.watchlist_service import WatchlistService

from src.ui.login_window import LoginWindow
from src.ui.register_window import RegisterWindow
from src.ui.account_window import AccountWindow
from src.ui.catalog_window import CatalogWindow
from src.ui.movie_detail_window import MovieDetailWindow
from src.ui.onboarding_window import OnboardingWindow

def main():
    app = QApplication(sys.argv)

    # Locate the external MovieLens dataset.
    dataset_root = Path(
        os.environ.get("MOVIEMATCH_DATA_ROOT", ".")
    ).expanduser().resolve()

    movie_db_path = dataset_root / "data" / "movies.db"

    # All repositories use the same database file.
    user_repository = UserRepository(
        db_path=str(movie_db_path)
    )

    favorite_genre_repository = FavoriteGenreRepository(
        db_path=str(movie_db_path)
    )
    auth_service = AuthService(user_repository)

    movie_repository = MovieRepository(
        db_path=str(movie_db_path)
    )

    rating_service = RatingService(
        RatingRepository(db_path=str(movie_db_path))
    )
    watchlist_service = WatchlistService(
        WatchlistRepository(db_path=str(movie_db_path))
    )

    # Both the catalog and the detail window go through CatalogService.
    catalog_service = CatalogService(movie_repository)
    detail_window = MovieDetailWindow(
        catalog_service,
        dataset_root=dataset_root,
        rating_service=rating_service,
        watchlist_service=watchlist_service,
    )

    # Initialize application windows.
    login_window = LoginWindow(auth_service)
    register_window = RegisterWindow(auth_service)

    available_genres = movie_repository.get_all_genres()

    onboarding_window = OnboardingWindow(available_genres)

    catalog_window = CatalogWindow(
        catalog_service,
        dataset_root=dataset_root,
    )

    # Track the active session and its account window.
    account_window = None
    current_user = None

    def show_register():
        login_window.hide()
        register_window.show()

    def show_login():
        nonlocal account_window, current_user

        # End the session and close authenticated windows.
        current_user = None

        detail_window.set_user(None)
        catalog_window.hide()
        detail_window.hide()

        if account_window is not None:
            account_window.hide()
            account_window.close()
            account_window = None

        register_window.hide()
        login_window.show()

        onboarding_window.hide()
        onboarding_window.reset_selection()

    def show_home(user):
        nonlocal current_user

        current_user = user

        if user.onboarding_complete:
            show_catalog()
        else:
            saved_genres = (
                favorite_genre_repository.get_user_favorite_genres(
                    user.user_id
                )
            )

            onboarding_window.set_selected_genres(saved_genres)

            login_window.hide()
            register_window.hide()
            onboarding_window.show()

    def show_catalog(user=None):
        nonlocal current_user

        if user is not None:
            current_user = user

        if current_user is None:
            show_login()
            return

        # The detail window needs to know who is rating and saving movies.
        detail_window.set_user(current_user.user_id)

        if account_window is not None:
            account_window.hide()

        login_window.hide()
        register_window.hide()
        onboarding_window.hide()

        catalog_window.setWindowTitle(
            f"MovieMatch - Welcome, {current_user.username}"
        )
        catalog_window.show()

    def show_account():
        nonlocal account_window

        if current_user is None:
            show_login()
            return

        # Create the account window once per authenticated session.
        if account_window is None:
            account_window = AccountWindow(
                auth_service,
                current_user,
            )

            account_window.account_deleted.connect(show_login)
            account_window.logout_requested.connect(show_login)
            account_window.back_to_catalog.connect(show_catalog)

        catalog_window.hide()
        account_window.show()

    def save_favorite_genres(genres):
        if current_user is None:
            return

        favorite_genre_repository.save_user_favorite_genres(
            current_user.user_id,
            genres,
        )

        print("Favorite genres saved:", genres)

    # Connect authentication and window navigation signals.
    login_window.open_register.connect(
        show_register
    )

    login_window.login_successful.connect(
        show_home
    )

    register_window.back_to_login.connect(
        show_login
    )

    catalog_window.open_account.connect(
        show_account
    )

    catalog_window.movie_selected.connect(
        detail_window.show_movie
    )

    onboarding_window.browse_requested.connect(
        show_catalog
    )

    onboarding_window.genres_selected.connect(
       save_favorite_genres
    )

    login_window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()