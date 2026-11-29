import os
import sys
from pathlib import Path

from PyQt6.QtGui import QIcon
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
from src.services.onboarding_service import (
    GENRES_STEP,
    OnboardingService,
    pending_onboarding_step,
)
from src.services.recommendation_service import RecommendationService

from src.ui.login_window import LoginWindow
from src.ui.register_window import RegisterWindow
from src.ui.account_window import AccountWindow
from src.ui.catalog_window import CatalogWindow
from src.ui.movie_detail_window import MovieDetailWindow
from src.ui.onboarding_window import OnboardingWindow
from src.ui.recommendations_window import RecommendationsWindow
from src.ui.watchlist_window import WatchlistWindow
from src.ui.theme import apply_theme
from src.ui.window_utils import switch_window

from src.ui.movie_rating_onboarding_window import (
    MovieRatingOnboardingWindow,
)

APP_ICON_PATH = Path(__file__).resolve().parent.parent / "assets" / "app_logo.jpg"
WINDOWS_APP_ID = "coen3410.moviematch"


def set_windows_app_id():
    """Give the process its own taskbar identity so Windows shows the
    app icon instead of the Python interpreter's icon."""
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            WINDOWS_APP_ID
        )


def main():
    set_windows_app_id()

    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon(str(APP_ICON_PATH)))

    apply_theme(app)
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

    rating_repository = RatingRepository(
        db_path=str(movie_db_path)
    )

    rating_service = RatingService(rating_repository)
    recommendation_service = RecommendationService(
        movie_repository, rating_repository, user_repository=user_repository,
        favorite_genre_repository=favorite_genre_repository,
    )
    recommendations_window = RecommendationsWindow(
        recommendation_service, dataset_root=dataset_root
    )

    onboarding_service = OnboardingService(
        rating_service,
        rating_repository,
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
        recommendation_service=recommendation_service,
    )

    # Initialize application windows.
    login_window = LoginWindow(auth_service)
    register_window = RegisterWindow(auth_service)

    # CatalogService hides excluded genres such as IMAX (W-2).
    available_genres = catalog_service.get_genres()
    
    onboarding_window = OnboardingWindow(available_genres)

    # FR-08 (Issue #13): The rating screen starts empty.
    # Movies are loaded after the user selects favorite genres.
    rating_onboarding_window = MovieRatingOnboardingWindow(
        [],
        dataset_root=dataset_root,
    )

    catalog_window = CatalogWindow(
        catalog_service,
        dataset_root=dataset_root,
    )

    # Track the active session and its account window.
    account_window = None
    watchlist_window = None
    current_user = None

    def show_register():
        switch_window(login_window, register_window)

    def show_login():
        nonlocal account_window, watchlist_window, current_user

        # End the session and close authenticated windows.
        current_user = None

        detail_window.set_user(None)
        recommendations_window.set_user(None)
        recommendations_window.hide()
        catalog_window.hide()
        detail_window.hide()

        catalog_window.reset_catalog()
        rating_onboarding_window.set_saved_ratings({})
        rating_onboarding_window.hide()
        rating_onboarding_window.continue_button.setEnabled(False)

        if account_window is not None:
            account_window.hide()
            account_window.close()
            account_window = None

        if watchlist_window is not None:
            watchlist_window.hide()
            watchlist_window.close()
            watchlist_window = None

        if register_window.isVisible():
            switch_window(register_window, login_window)
        else:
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
            show_genre_onboarding()

    def show_genre_onboarding():
        """Show genre selection with the user's saved genres checked."""
        saved_genres = (
            favorite_genre_repository.get_user_favorite_genres(
                current_user.user_id
            )
        )

        onboarding_window.set_selected_genres(saved_genres)

        login_window.hide()
        register_window.hide()
        rating_onboarding_window.hide()
        onboarding_window.show()

    def resume_onboarding():
        """Open the pending onboarding step from the catalog (FR-08)."""
        if current_user is None:
            show_login()
            return

        saved_genres = (
            favorite_genre_repository.get_user_favorite_genres(
                current_user.user_id
            )
        )

        step = pending_onboarding_step(
            current_user.onboarding_complete,
            bool(saved_genres),
        )

        if step is None:
            return

        catalog_window.hide()
        detail_window.hide()

        if step == GENRES_STEP:
            show_genre_onboarding()
        else:
            show_rating_onboarding()

    def show_catalog(user=None):
        nonlocal current_user

        if user is not None:
            current_user = user

        if current_user is None:
            show_login()
            return

        # The detail window needs to know who is rating and saving movies.
        detail_window.set_user(current_user.user_id)
        recommendations_window.set_user(current_user.user_id)
        recommendations_window.hide()

        if account_window is not None:
            account_window.hide()

        if watchlist_window is not None:
            watchlist_window.hide()

        login_window.hide()
        register_window.hide()
        onboarding_window.hide()
        rating_onboarding_window.hide()

        catalog_window.set_onboarding_pending(
            not current_user.onboarding_complete
        )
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
                watchlist_service,
                dataset_root=dataset_root,
            )

            account_window.account_deleted.connect(show_login)
            account_window.logout_requested.connect(show_login)
            account_window.back_to_catalog.connect(show_catalog)
            account_window.movie_selected.connect(detail_window.show_movie)
            account_window.window_closed.connect(detail_window.hide)

            # Navigate to the complete watchlist.
            account_window.open_watchlist.connect(
                show_watchlist
            )

        catalog_window.hide()
        recommendations_window.hide()

        if watchlist_window is not None:
            watchlist_window.hide()

        account_window.refresh_watchlist_preview()
        account_window.show()
        account_window.raise_()
        account_window.activateWindow()

    def show_watchlist():
        nonlocal watchlist_window

        if current_user is None:
            show_login()
            return

        # Create the full watchlist once per authenticated session.
        if watchlist_window is None:
            watchlist_window = WatchlistWindow(
                watchlist_service,
                current_user.user_id,
                dataset_root=dataset_root,
            )

            watchlist_window.back_to_account.connect(show_account)

            watchlist_window.movie_selected.connect(detail_window.show_movie)

            watchlist_window.window_closed.connect(detail_window.hide)

        # Hide the Account window before showing the Watchlist.
        if account_window is not None:
            account_window.hide()

        catalog_window.hide()
        recommendations_window.hide()

        # Reload saved movies whenever the window opens.
        watchlist_window.refresh_watchlist()
        watchlist_window.show()
        watchlist_window.raise_()
        watchlist_window.activateWindow()

    def show_recommendations():
        if current_user is None:
            show_login()
            return

        recommendations_window.set_user(current_user.user_id)
        catalog_window.hide()
        if account_window is not None:
            account_window.hide()
        recommendations_window.refresh()
        recommendations_window.show()
        recommendations_window.raise_()
        recommendations_window.activateWindow()

    def update_finish_button():
        """Enable Finish only when FR-08 requirements are satisfied."""

        if current_user is None:
            rating_onboarding_window.continue_button.setEnabled(False)
            return

        # Check the user's saved favorite genres.
        saved_genres = (
            favorite_genre_repository.get_user_favorite_genres(
                current_user.user_id
            )
        )

        # Check for at least five distinct saved movie ratings.
        has_five_ratings = onboarding_service.has_completed_ratings(
            current_user.user_id
        )

        # FR-08: Both requirements must be satisfied.
        can_finish = bool(saved_genres) and has_five_ratings

        rating_onboarding_window.continue_button.setEnabled(
            can_finish
        )

    def show_rating_onboarding():
        if current_user is None:
            show_login()
            return

        # FR-08: Retrieve the user's saved favorite genres.
        saved_genres = (
            favorite_genre_repository.get_user_favorite_genres(
                current_user.user_id
            )
        )

        # Retrieve popular movies matching at least one selected genre.
        popular_movies = movie_repository.get_popular_movies_by_genres(
            saved_genres,
            limit=OnboardingService.SUGGESTED_MOVIES,
        )

        # Refresh the movie cards before restoring saved ratings.
        rating_onboarding_window.set_movies(popular_movies)

        saved_ratings = {
            rating.movie_id: rating.rating
            for rating in rating_service.get_user_ratings(
                current_user.user_id
            )
        }

        rating_onboarding_window.set_saved_ratings(
            saved_ratings
        )

        onboarding_window.hide()
        login_window.hide()
        register_window.hide()

        count = onboarding_service.get_rating_count(
            current_user.user_id
        )

        rating_onboarding_window.set_progress(
            count, OnboardingService.REQUIRED_RATINGS
        )
        update_finish_button()
        rating_onboarding_window.show()

    def save_onboarding_rating(movie_id, rating):
        """Save a movie rating immediately during onboarding."""

        if current_user is None:
            return

        # FR-08 (Issue #13): Persist each rating as soon as
        # the user selects it, without waiting for Continue.
        count = onboarding_service.save_ratings(
            current_user.user_id,
            {movie_id: rating},
        )

        # Update progress using the number of distinct saved ratings.
        rating_onboarding_window.set_progress(
            count, OnboardingService.REQUIRED_RATINGS
        )
        update_finish_button()

    def submit_onboarding_ratings(ratings):
        if current_user is None:
            show_login()
            return

        # FR-08: Ratings are already persisted individually.
        # Finish only needs to verify the saved rating count.
        count = onboarding_service.get_rating_count(
            current_user.user_id
        )

        rating_onboarding_window.set_progress(
            count, OnboardingService.REQUIRED_RATINGS
        )

        # Retrieve the user's saved favorite genres.
        saved_genres = (
            favorite_genre_repository.get_user_favorite_genres(
                current_user.user_id
            )
        )

        # FR-08: Both requirements must be satisfied.
        has_selected_genres = bool(saved_genres)

        has_rated_five_movies = (
            onboarding_service.has_completed_ratings(
                current_user.user_id
            )
        )

        if has_selected_genres and has_rated_five_movies:
            user_repository.set_onboarding_complete(
                current_user.user_id
            )
            # Keep the session in sync so Complete Onboarding disappears.
            current_user.onboarding_complete = True

            show_catalog()

    def remove_onboarding_rating(movie_id):
        if current_user is None:
            show_login()
            return

        count = onboarding_service.remove_rating(
            current_user.user_id,
            movie_id,
        )

        rating_onboarding_window.clear_movie_rating(movie_id)

        rating_onboarding_window.set_progress(
            count, OnboardingService.REQUIRED_RATINGS
        )
        update_finish_button()

    def save_favorite_genres(genres):
        if current_user is None:
            return

        favorite_genre_repository.save_user_favorite_genres(
            current_user.user_id,
            genres,
        )

        show_rating_onboarding()

    def shutdown_application():
        """Close MovieMatch windows and finish background work."""
        detail_window.close()
        recommendations_window.close()

        detail_window.wait_for_workers()
        recommendations_window.wait_for_workers()

        for window in (
            login_window,
            register_window,
            onboarding_window,
            rating_onboarding_window,
        ):
            window.close()

        if account_window is not None:
            account_window.close()

        if watchlist_window is not None:
            watchlist_window.close()
        app.quit()

    # Connect authentication and window navigation signals.
    login_window.open_register.connect(show_register)

    login_window.login_successful.connect(show_home)

    register_window.back_to_login.connect(show_login)

    catalog_window.open_account.connect(show_account)

    catalog_window.open_recommendations.connect(show_recommendations)

    catalog_window.exit_requested.connect(shutdown_application)

    recommendations_window.movie_selected.connect(detail_window.show_movie)

    recommendations_window.back_to_catalog.connect(show_catalog)

    catalog_window.movie_selected.connect(detail_window.show_movie)

    onboarding_window.browse_requested.connect(show_catalog)

    onboarding_window.genres_selected.connect(save_favorite_genres)

    rating_onboarding_window.ratings_submitted.connect(submit_onboarding_ratings)

    # FR-08: Save individual ratings immediately when selected.
    rating_onboarding_window.rating_changed.connect(save_onboarding_rating)

    rating_onboarding_window.rating_removal_requested.connect(remove_onboarding_rating)

    # FR-08: Allow incomplete users to browse the catalog.
    # Their onboarding status remains unchanged.
    rating_onboarding_window.browse_requested.connect(show_catalog)

    # FR-08: Go back to genre selection, or resume onboarding from the catalog.
    rating_onboarding_window.back_requested.connect(show_genre_onboarding)
    catalog_window.resume_onboarding.connect(resume_onboarding)

    login_window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
