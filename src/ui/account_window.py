from pathlib import Path

from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtWidgets import (
    QWidget,
    QLabel,
    QVBoxLayout,
    QMessageBox,
    QScrollArea,
)

from src.models.user import User
from src.services.auth_service import AuthService
from src.services.watchlist_service import WatchlistService
from src.ui.movie_card_utils import create_movie_card
from src.ui.password_field import PasswordField
from src.ui.layout_utils import clear_layout
from src.ui.keyboard_button import KeyboardButton
from src.ui.movie_list_navigator import MovieListNavigator

class AccountWindow(QWidget):
    account_deleted = pyqtSignal()
    logout_requested = pyqtSignal()
    back_to_catalog = pyqtSignal()
    open_watchlist = pyqtSignal()
    movie_selected = pyqtSignal(int)
    window_closed = pyqtSignal()

    def __init__(
        self,
        auth_service: AuthService,
        user: User,
        watchlist_service: WatchlistService,
        dataset_root: str | Path = ".",
    ):
        super().__init__()

        self.auth_service = auth_service
        self.user = user
        self.watchlist_service = watchlist_service
        self.dataset_root = Path(dataset_root)

        self.setWindowTitle("Account Management")
        self.setMinimumWidth(350)

        # Account information
        self.username_label = QLabel(
            f"Logged in as: {self.user.username}"
        )

        # Account deletion
        self.password_input = PasswordField(
            placeholder="Enter password to confirm deletion"
        )

        self.delete_button = KeyboardButton("Delete Account")
        self.logout_button = KeyboardButton("Log Out")
        self.catalog_button = KeyboardButton("Back to Catalog")

        # Watchlist preview
        self.watchlist_label = QLabel("My Watchlist")
        self.watchlist_label.setStyleSheet(
            "font-size: 18px; font-weight: bold;"
        )

        self.watchlist_status = QLabel()
        self.watchlist_status.setWordWrap(True)

        self.watchlist_scroll = QScrollArea()
        self.watchlist_scroll.setWidgetResizable(True)
        self.watchlist_scroll.setMaximumHeight(380)
        self.watchlist_scroll.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        self.watchlist_container = QWidget()
        self.watchlist_layout = QVBoxLayout(
            self.watchlist_container
        )

        self.watchlist_scroll.setWidget(
            self.watchlist_container
        )
        self.watchlist_navigator = MovieListNavigator(
            self.watchlist_scroll, orientation="vertical"
        )

        # Full watchlist button
        self.watchlist_button = KeyboardButton(
            "View Full Watchlist"
        )

        # Main layout
        layout = QVBoxLayout()

        layout.addWidget(QLabel("Account Management"))
        layout.addWidget(self.username_label)
        layout.addWidget(self.catalog_button)

        # Watchlist section
        layout.addWidget(self.watchlist_label)
        layout.addWidget(self.watchlist_status)
        layout.addWidget(self.watchlist_scroll)
        layout.addWidget(self.watchlist_button)

        # Account actions
        layout.addWidget(self.password_input)
        layout.addWidget(self.delete_button)
        layout.addWidget(self.logout_button)

        self.setLayout(layout)

        self.password_input.input.setAccessibleName(
            "Password to confirm account deletion"
        )
        self.delete_button.setAccessibleDescription(
            "Permanently delete this account after password confirmation."
        )
        self.setTabOrder(self.catalog_button, self.watchlist_button)
        self.setTabOrder(self.watchlist_button, self.password_input.input)
        self.setTabOrder(self.password_input.input, self.password_input.toggle_button)
        self.setTabOrder(self.password_input.toggle_button, self.delete_button)
        self.setTabOrder(self.delete_button, self.logout_button)
        self.setTabOrder(self.logout_button, self.catalog_button)

        # Signal connections
        self.delete_button.clicked.connect(
            self.delete_account
        )
        self.logout_button.clicked.connect(
            self.logout_requested.emit
        )
        self.catalog_button.clicked.connect(
            self.back_to_catalog.emit
        )
        self.watchlist_button.clicked.connect(
            self.open_watchlist.emit
        )

    def clear_watchlist_preview(self):
        """Remove existing preview cards."""
        self.watchlist_navigator.clear()
        clear_layout(self.watchlist_layout)

    def refresh_watchlist_preview(self):
        """Display up to six saved movies."""
        self.clear_watchlist_preview()

        try:
            movies = self.watchlist_service.get_watchlist(
                self.user.user_id
            )

        except Exception as error:
            self.watchlist_status.setText(
                "Unable to load your watchlist."
            )
            print(f"Watchlist loading error: {error}")
            return

        if not movies:
            self.watchlist_status.setText(
                "Your watchlist is empty. "
                "Browse the catalog to save movies!"
            )
            self.watchlist_scroll.hide()
            return

        self.watchlist_status.setText(
            f"You have {len(movies)} saved movie(s)."
        )

        self.watchlist_scroll.show()

        for movie in movies[:6]:
            card = create_movie_card(
                movie,
                self.dataset_root,
                self.movie_selected.emit,
            )

            self.watchlist_layout.addWidget(card)
            self.watchlist_navigator.add_card(card)

        if self.watchlist_navigator.cards:
            self.setTabOrder(self.catalog_button, self.watchlist_navigator.cards[0])
            for current, following in zip(
                self.watchlist_navigator.cards,
                self.watchlist_navigator.cards[1:],
            ):
                self.setTabOrder(current, following)
            self.setTabOrder(
                self.watchlist_navigator.cards[-1], self.watchlist_button
            )

        self.watchlist_layout.addStretch()

    def closeEvent(self, event):
        """Notify the application when My Account closes."""
        self.window_closed.emit()
        super().closeEvent(event)

    def showEvent(self, event):
        super().showEvent(event)
        self.catalog_button.setFocus()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.back_to_catalog.emit()
            event.accept()
            return
        super().keyPressEvent(event)

    def delete_account(self):
        """Delete the current account after confirmation."""
        password = self.password_input.text()

        if not password:
            QMessageBox.warning(
                self,
                "Delete Account",
                "Please enter your password.",
            )
            return

        confirmation = QMessageBox.question(
            self,
            "Confirm Account Deletion",
            "Are you sure you want to permanently delete "
            "your account and its associated data?",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if confirmation != QMessageBox.StandardButton.Yes:
            return

        try:
            self.auth_service.delete_account(
                self.user.user_id,
                password,
            )

            self.password_input.clear()

            QMessageBox.information(
                self,
                "Account Deleted",
                "Your account has been deleted successfully.",
            )

            self.account_deleted.emit()

        except ValueError as error:
            QMessageBox.warning(
                self,
                "Delete Account",
                str(error),
            )

        except RuntimeError as error:
            QMessageBox.critical(
                self,
                "Delete Account",
                str(error),
            )
