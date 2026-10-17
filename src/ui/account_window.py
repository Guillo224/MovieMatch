
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QWidget,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QMessageBox,
)

from src.services.auth_service import AuthService
from src.models.user import User


class AccountWindow(QWidget):
    account_deleted = pyqtSignal()
    logout_requested = pyqtSignal()
    back_to_catalog = pyqtSignal()

    def __init__(self, auth_service: AuthService, user: User):
        super().__init__()

        self.auth_service = auth_service
        self.user = user

        self.setWindowTitle("Account Management")
        self.setMinimumWidth(350)

        self.username_label = QLabel(
            f"Logged in as: {self.user.username}"
        )

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText(
            "Enter password to confirm deletion"
        )
        self.password_input.setEchoMode(
            QLineEdit.EchoMode.Password
        )

        self.delete_button = QPushButton("Delete Account")
        self.logout_button = QPushButton("Log Out")
        self.catalog_button = QPushButton("Back to Catalog")

        layout = QVBoxLayout()
        layout.addWidget(QLabel("Account Management"))
        layout.addWidget(self.username_label)
        layout.addWidget(self.catalog_button)
        layout.addWidget(self.password_input)
        layout.addWidget(self.delete_button)
        layout.addWidget(self.logout_button)

        self.setLayout(layout)

        self.delete_button.clicked.connect(
            self.delete_account
        )
        self.logout_button.clicked.connect(
            self.logout_requested.emit
        )
        self.catalog_button.clicked.connect(
            self.back_to_catalog.emit
        )

    def delete_account(self):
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
