import sys

from PyQt6.QtWidgets import QApplication

from src.database.movie_repository import MovieRepository
from src.ui.catalog_window import CatalogWindow


def main():
    app = QApplication(sys.argv)

    repository = MovieRepository()
    window = CatalogWindow(repository)

    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()