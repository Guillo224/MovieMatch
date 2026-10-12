import sys
import os
from pathlib import Path

from PyQt6.QtWidgets import QApplication

from src.database.movie_repository import MovieRepository
from src.ui.catalog_window import CatalogWindow


def main():
    app = QApplication(sys.argv)

    # Dataset location (configurable for each developer)
    dataset_root = Path(
        os.environ.get("MOVIEMATCH_DATA_ROOT", ".")
    ).expanduser().resolve()

    # Connect to the movie database
    repository = MovieRepository(
        db_path=str(dataset_root / "data" / "movies.db")
    )

    # Create the catalog window
    window = CatalogWindow(
        repository,
        dataset_root=dataset_root,
    )

    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()