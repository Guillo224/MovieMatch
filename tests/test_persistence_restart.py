# test_persistence_restart.py python script

# Python script that verifies data remains available after application restart

"""
test_persistence_restart.py - Issue #9, checklist items 9 and 10.

Item 9: data is still there after the app restarts (favorite genres added in #30) The "before" and
"after" run in two separate Python processes, just like closing MovieMatch
and opening it again. They share no memory, so the data can only come
from the .db file (NFR-03).

Item 10: the GUI never talks to SQLite directly.
"""

import ast  # reads Python code as a tree, used to find the real imports in the GUI files
import json  # the second process prints its results as JSON so the test can read them back
import subprocess  # starts separate Python processes to simulate closing and reopening the app
import sys  # sys.executable gives the same Python that is running the tests
from pathlib import Path  # builds file paths that work on Windows and Linux

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# First "app session": save some data, then the process ends.

FIRST_RUN = """
import sys
from src.database.favorite_genre_repository import FavoriteGenreRepository
from src.database.movie_repository import MovieRepository
from src.database.rating_repository import RatingRepository
from src.database.user_repository import UserRepository
from src.database.watchlist_repository import WatchlistRepository
from src.models.movie import Movie

db = sys.argv[1]
movies = MovieRepository(db)
movies.save_movie(Movie(1, "Toy Story", 1995, genres=["Animation", "Comedy"]))
movies.save_movie(Movie(2, "Jumanji", 1995, genres=["Adventure"]))

users = UserRepository(db)
user = users.create_user("pablo", "hash", "salt")
users.set_onboarding_complete(user.user_id)

RatingRepository(db).rate_movie(user.user_id, 1, 4.5)
WatchlistRepository(db).add_to_watchlist(user.user_id, 2)
FavoriteGenreRepository(db).save_user_favorite_genres(user.user_id, ["Comedy", "Animation"])
"""

# Second "app session": a brand new process reads everything back.

SECOND_RUN = """
import json, sys
from src.database.favorite_genre_repository import FavoriteGenreRepository
from src.database.movie_repository import MovieRepository
from src.database.rating_repository import RatingRepository
from src.database.user_repository import UserRepository
from src.database.watchlist_repository import WatchlistRepository

db = sys.argv[1]
user = UserRepository(db).get_user_by_username("pablo")
print(json.dumps({
    "user_found": user is not None,
    "onboarding_complete": user.onboarding_complete,
    "genres": MovieRepository(db).get_movie(1).genres,
    "rating": RatingRepository(db).get_rating(user.user_id, 1).rating,
    "watchlist": [m.title for m in WatchlistRepository(db).get_watchlist(user.user_id)],
    "favorite_genres": FavoriteGenreRepository(db).get_user_favorite_genres(user.user_id),
}))
"""


def _run(code, db_path):
    # Runs the code in a separate Python process from the project root.
    result = subprocess.run(
        [sys.executable, "-c", code, str(db_path)],
        cwd=PROJECT_ROOT,
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
    # If the process crashed, show its error in the test output.
    assert result.returncode == 0, result.stderr
    return result.stdout


# item 9: data survives a restart

def test_data_remains_available_after_application_restart(tmp_path):
    db_path = tmp_path / "restart_test.db"

    _run(FIRST_RUN, db_path)            # open the app, save data, close it
    output = _run(SECOND_RUN, db_path)  # open the app again
    data = json.loads(output)

    assert data == {
        "user_found": True,
        "onboarding_complete": True,
        "genres": ["Animation", "Comedy"],
        "rating": 4.5,
        "watchlist": ["Jumanji"],
        "favorite_genres": ["Animation", "Comedy"],
    }


# item 10: database code stays out of the GUI

# Modules the GUI should never import. It should go through
# the services and repositories instead.
FORBIDDEN_IN_GUI = ("sqlite3", "db.db_init", "src.database.connection")


def _imported_modules(path):
    # Reads the file's code and lists every module it imports.
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name
        elif isinstance(node, ast.ImportFrom) and node.module:
            yield node.module


def test_gui_does_not_access_the_database_directly():
    ui_files = list((PROJECT_ROOT / "src" / "ui").glob("*.py"))
    assert ui_files, "src/ui should contain the GUI modules"

    offenders = [
        f"{path.name} imports {module}"
        for path in ui_files
        for module in _imported_modules(path)
        if module.startswith(FORBIDDEN_IN_GUI)
    ]
    assert offenders == [], (
        "GUI code must use services/repositories, not SQLite: " + "; ".join(offenders)
    )