
from pathlib import Path

from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtWidgets import (
    QWidget,
    QLabel,
    QVBoxLayout,
    QHBoxLayout,
    QMessageBox,
    QScrollArea,
    QFrame,
    QLayout,
)

from src.models.user import User
from src.services.auth_service import AuthService
from src.services.watchlist_service import WatchlistService
from src.ui.movie_card_utils import create_movie_card
from src.ui.password_field import PasswordField
from src.ui.layout_utils import clear_layout
from src.ui.keyboard_button import KeyboardButton
from src.ui.movie_list_navigator import MovieListNavigator
from src.ui.theme import PRIMARY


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

        self.setWindowTitle("MovieMatch — My Account")
        self.setProperty("page", True)
        self.setMinimumSize(760, 480)
        self.resize(1200, 900)

        self._build_ui()

    def _build_ui(self):
        """Construct the personal account dashboard."""

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self._build_header(layout)

        # Scrollable dashboard
        self.page_scroll = QScrollArea()
        self.page_scroll.setWidgetResizable(True)
        self.page_scroll.setFocusPolicy(
            Qt.FocusPolicy.NoFocus
        )
        self.page_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        content = QWidget()
        content.setProperty("page", True)

        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(24, 24, 24, 24)
        content_layout.setSpacing(16)

        self._build_profile(content_layout)
        self._build_statistics(content_layout)

        content_layout.addSpacing(8)
        self._add_divider(content_layout)
        content_layout.addSpacing(8)

        self._build_watchlist(content_layout)

        content_layout.addSpacing(8)
        self._add_divider(content_layout)
        content_layout.addSpacing(8)

        self._build_account_settings(content_layout)

        content_layout.addStretch(1)

        self.page_scroll.setWidget(content)
        layout.addWidget(self.page_scroll, 1)

        # Signal connections
        self.catalog_button.clicked.connect(
            self._clear_sensitive_data
        )
        self.catalog_button.clicked.connect(
            self.back_to_catalog.emit
        )

        self.logout_button.clicked.connect(
            self._clear_sensitive_data
        )
        self.logout_button.clicked.connect(
            self.logout_requested.emit
        )

        self.watchlist_button.clicked.connect(
            self._clear_sensitive_data
        )
        self.watchlist_button.clicked.connect(
            self.open_watchlist.emit
        )

        self.delete_button.clicked.connect(
            self.delete_account
        )

        self._update_tab_order()

    def _build_header(self, layout):
        """Build the branded navigation header."""

        header = QFrame()
        header.setObjectName("catalogHeader")

        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(24, 14, 24, 14)
        header_layout.setSpacing(12)

        brand = QLabel(
            f'Movie<span style="color: {PRIMARY};">Match</span>'
        )
        brand.setObjectName("catalogBrand")

        self.catalog_button = KeyboardButton(
            "Back to Catalog"
        )
        self.catalog_button.setMinimumHeight(40)

        header_layout.addWidget(brand)
        header_layout.addStretch(1)
        header_layout.addWidget(self.catalog_button)

        layout.addWidget(header)

    def _build_profile(self, layout):
        """Display the authenticated user's profile."""

        profile = QHBoxLayout()
        profile.setSpacing(18)

        initial = self.user.username[:1].upper() or "?"

        avatar = QLabel(initial)
        avatar.setObjectName("dashboardAvatar")
        avatar.setFixedSize(76, 76)
        avatar.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        avatar.setTextFormat(
            Qt.TextFormat.PlainText
        )

        profile_details = QVBoxLayout()
        profile_details.setSpacing(4)

        eyebrow = QLabel("YOUR PERSONAL SPACE")
        eyebrow.setObjectName("accountEyebrow")

        heading = QLabel("My Account")
        heading.setObjectName("accountHeading")

        self.username_label = QLabel(
            f"Welcome back, {self.user.username}."
        )
        self.username_label.setObjectName(
            "dashboardWelcome"
        )
        self.username_label.setTextFormat(
            Qt.TextFormat.PlainText
        )
        self.username_label.setWordWrap(True)

        profile_details.addWidget(eyebrow)
        profile_details.addWidget(heading)
        profile_details.addWidget(self.username_label)

        self.logout_button = KeyboardButton("Log Out")
        self.logout_button.setMinimumHeight(44)
        self.logout_button.setMinimumWidth(110)

        profile.addWidget(
            avatar,
            alignment=Qt.AlignmentFlag.AlignVCenter,
        )
        profile.addLayout(profile_details, 1)
        profile.addWidget(
            self.logout_button,
            alignment=Qt.AlignmentFlag.AlignVCenter,
        )

        layout.addLayout(profile)

    def _build_statistics(self, layout):
        """Display a summary of the user's collection."""

        statistics = QHBoxLayout()
        statistics.setSpacing(16)

        # Saved movie count
        saved_panel = QFrame()
        saved_panel.setObjectName("dashboardStatPanel")

        saved_layout = QVBoxLayout(saved_panel)
        saved_layout.setContentsMargins(18, 14, 18, 14)
        saved_layout.setSpacing(4)

        saved_heading = QLabel("YOUR COLLECTION")
        saved_heading.setObjectName("accountEyebrow")

        self.saved_count_label = QLabel("—")
        self.saved_count_label.setObjectName(
            "dashboardStat"
        )

        saved_description = QLabel("Saved movies")
        saved_description.setProperty("role", "muted")

        saved_layout.addWidget(saved_heading)
        saved_layout.addWidget(self.saved_count_label)
        saved_layout.addWidget(saved_description)

        # Account information
        member_panel = QFrame()
        member_panel.setObjectName("dashboardStatPanel")

        member_layout = QVBoxLayout(member_panel)
        member_layout.setContentsMargins(18, 14, 18, 14)
        member_layout.setSpacing(4)

        member_heading = QLabel("YOUR ACCOUNT")
        member_heading.setObjectName("accountEyebrow")

        member_value = QLabel("Member")
        member_value.setObjectName("dashboardStat")

        member_description = QLabel(
            "MovieMatch account"
        )
        member_description.setProperty("role", "muted")

        member_layout.addWidget(member_heading)
        member_layout.addWidget(member_value)
        member_layout.addWidget(member_description)

        statistics.addWidget(saved_panel, 1)
        statistics.addWidget(member_panel, 1)

        layout.addLayout(statistics)

    def _build_watchlist(self, layout):
        """Build the horizontal poster collection."""

        collection_header = QHBoxLayout()
        collection_header.setSpacing(12)

        collection_details = QVBoxLayout()
        collection_details.setSpacing(4)

        self.watchlist_label = QLabel("My Watchlist")
        self.watchlist_label.setProperty(
            "role", "section"
        )

        subtitle = QLabel(
            "Your next movie night starts here."
        )
        subtitle.setProperty("role", "muted")
        subtitle.setWordWrap(True)

        collection_details.addWidget(
            self.watchlist_label
        )
        collection_details.addWidget(subtitle)

        self.watchlist_button = KeyboardButton(
            "View Full Watchlist"
        )
        self.watchlist_button.setMinimumHeight(44)

        collection_header.addLayout(
            collection_details, 1
        )
        collection_header.addWidget(
            self.watchlist_button
        )

        layout.addLayout(collection_header)

        self.watchlist_status = QLabel()
        self.watchlist_status.setProperty(
            "role", "muted"
        )
        self.watchlist_status.setWordWrap(True)

        layout.addWidget(self.watchlist_status)

        # Horizontal poster shelf
        self.watchlist_scroll = QScrollArea()
        self.watchlist_scroll.setWidgetResizable(True)
        self.watchlist_scroll.setFocusPolicy(
            Qt.FocusPolicy.NoFocus
        )

        self.watchlist_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )
        self.watchlist_scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        self.watchlist_scroll.setFixedHeight(390)

        self.watchlist_container = QWidget()

        self.watchlist_layout = QHBoxLayout(
            self.watchlist_container
        )
        self.watchlist_layout.setContentsMargins(
            0, 4, 0, 4
        )
        self.watchlist_layout.setSpacing(12)
        self.watchlist_layout.setSizeConstraint(
            QLayout.SizeConstraint.SetMinAndMaxSize
        )

        self.watchlist_scroll.setWidget(
            self.watchlist_container
        )

        self.watchlist_navigator = MovieListNavigator(
            self.watchlist_scroll,
            orientation="horizontal",
        )

        layout.addWidget(self.watchlist_scroll)

    def _build_account_settings(self, layout):
        """Build collapsible account management controls."""

        settings_header = QHBoxLayout()
        settings_header.setSpacing(12)

        settings_details = QVBoxLayout()
        settings_details.setSpacing(4)

        settings_heading = QLabel("Account Settings")
        settings_heading.setProperty("role", "section")

        settings_description = QLabel(
            "Manage your account and associated data."
        )
        settings_description.setProperty("role", "muted")
        settings_description.setWordWrap(True)

        settings_details.addWidget(settings_heading)
        settings_details.addWidget(settings_description)

        self.settings_button = KeyboardButton(
            "Manage Account"
        )
        self.settings_button.setCheckable(True)
        self.settings_button.setMinimumHeight(44)
        self.settings_button.setAccessibleDescription(
            "Show or hide account deletion settings."
        )

        settings_header.addLayout(settings_details, 1)
        settings_header.addWidget(self.settings_button)

        layout.addLayout(settings_header)

        # Collapsible danger zone
        self.danger_panel = QFrame()
        self.danger_panel.setObjectName(
            "accountDangerPanel"
        )

        danger_layout = QVBoxLayout(self.danger_panel)
        danger_layout.setContentsMargins(18, 18, 18, 18)
        danger_layout.setSpacing(12)

        danger_heading = QLabel("Danger zone")
        danger_heading.setObjectName(
            "accountDangerHeading"
        )

        danger_description = QLabel(
            "Permanently delete your account and all "
            "associated data. This action cannot be undone."
        )
        danger_description.setProperty("role", "muted")
        danger_description.setWordWrap(True)

        password_label = QLabel("Confirm your password")

        self.password_input = PasswordField(
            placeholder="Password"
        )
        self.password_input.setMaximumWidth(400)

        password_label.setBuddy(
            self.password_input.input
        )

        self.password_input.input.setAccessibleName(
            "Password to confirm account deletion"
        )

        self.delete_button = KeyboardButton(
            "Delete Account"
        )
        self.delete_button.setProperty("role", "danger")
        self.delete_button.setMinimumHeight(44)
        self.delete_button.setMaximumWidth(200)

        self.delete_button.setAccessibleDescription(
            "Permanently delete this account after "
            "password confirmation."
        )

        danger_layout.addWidget(danger_heading)
        danger_layout.addWidget(danger_description)
        danger_layout.addWidget(password_label)
        danger_layout.addWidget(self.password_input)
        danger_layout.addWidget(self.delete_button)

        layout.addWidget(self.danger_panel)

        self.danger_panel.hide()

        self.settings_button.toggled.connect(
            self._toggle_account_settings
        )

    def _toggle_account_settings(self, expanded):
        """Show or hide account deletion controls."""

        self.danger_panel.setVisible(expanded)

        self.settings_button.setText(
            "Hide Settings" if expanded
            else "Manage Account"
        )

        if expanded:
            self.password_input.input.setFocus()
            self.page_scroll.ensureWidgetVisible(
                self.danger_panel
            )
        else:
            self.password_input.clear()
            self.settings_button.setFocus()

    def _add_divider(self, layout):
        """Add a themed section separator."""

        divider = QFrame()
        divider.setProperty("role", "divider")
        layout.addWidget(divider)

    def _update_tab_order(self):
        """Maintain keyboard navigation across the dashboard."""

        widgets = [
            self.catalog_button,
            self.logout_button,
            self.watchlist_button,
            *self.watchlist_navigator.cards,
            self.settings_button,
            self.password_input.input,
            self.password_input.toggle_button,
            self.delete_button,
        ]

        for current, following in zip(
            widgets, widgets[1:]
        ):
            self.setTabOrder(current, following)

        self.setTabOrder(widgets[-1], widgets[0])

    def clear_watchlist_preview(self):
        """Remove existing preview cards."""

        self.watchlist_navigator.clear()
        clear_layout(self.watchlist_layout)

        self.watchlist_scroll.horizontalScrollBar().setValue(0)

        self._update_tab_order()

    def refresh_watchlist_preview(self):
        """Display up to six saved movies."""

        self.clear_watchlist_preview()

        try:
            movies = self.watchlist_service.get_watchlist(
                self.user.user_id
            )

        except Exception as error:
            self.saved_count_label.setText("—")

            self.watchlist_status.setText(
                "Unable to load your watchlist."
            )

            print(f"Watchlist loading error: {error}")

            self.watchlist_scroll.hide()
            return

        self.saved_count_label.setText(str(len(movies)))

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
                presentation="poster",
            )

            self.watchlist_layout.addWidget(
                card,
                alignment=Qt.AlignmentFlag.AlignTop,
            )

            self.watchlist_navigator.add_card(card)

        self.watchlist_layout.addStretch(1)

        self._update_tab_order()

    def closeEvent(self, event):
        """Notify the application when My Account closes."""

        self._clear_sensitive_data()
        self.window_closed.emit()
        super().closeEvent(event)

    def showEvent(self, event):
        super().showEvent(event)

        self.page_scroll.verticalScrollBar().setValue(0)
        self.catalog_button.setFocus()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self._clear_sensitive_data()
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

    def _clear_sensitive_data(self):
        """Clear sensitive account data before navigation."""

        self.password_input.clear()
        self.settings_button.setChecked(False)