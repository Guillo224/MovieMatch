
"""Enforce the UI -> services -> repositories dependency boundary."""

import ast
from importlib.util import resolve_name
from pathlib import Path

import pytest


PROJECT_ROOT = Path(__file__).resolve().parents[1]
UI_ROOT = PROJECT_ROOT / "src" / "ui"


def _is_database_module(module: str) -> bool:
    """Return whether a module belongs to the persistence layer."""
    return (
        module == "src.database"
        or module.startswith("src.database.")
    )


def _get_package(path: Path) -> str:
    """Determine the importing file's package."""
    relative_path = path.relative_to(PROJECT_ROOT)
    return ".".join(relative_path.parent.parts)


def _imports_database(node: ast.AST, package: str) -> bool:
    """Detect absolute and relative imports of the database layer."""

    if isinstance(node, ast.Import):
        return any(
            _is_database_module(alias.name)
            for alias in node.names
        )

    if isinstance(node, ast.ImportFrom):
        module = node.module or ""

        if node.level:
            relative_name = "." * node.level + module
            module = resolve_name(relative_name, package)

        if _is_database_module(module):
            return True

        return any(
            _is_database_module(f"{module}.{alias.name}")
            for alias in node.names
        )

    return False


@pytest.mark.parametrize(
    "source, package, expected",
    [
        # Prohibited absolute imports.
        ("import src.database", "src.ui", True),
        ("import src.database.errors", "src.ui", True),
        ("import src.database as db", "src.ui", True),
        ("from src.database import errors", "src.ui", True),
        (
            "from src.database.movie_repository import MovieRepository",
            "src.ui",
            True,
        ),
        ("from src import database", "src.ui", True),
        ("from src import database as db", "src.ui", True),

        # Prohibited relative imports.
        (
            "from ..database.errors import DatabaseError",
            "src.ui",
            True,
        ),
        (
            "from ..database.movie_repository import MovieRepository",
            "src.ui",
            True,
        ),
        ("from .. import database", "src.ui", True),

        # Prohibited imports from nested UI packages.
        (
            "from ...database.errors import DatabaseError",
            "src.ui.widgets",
            True,
        ),
        ("from ... import database", "src.ui.widgets", True),

        # Permitted imports.
        ("import ast", "src.ui", False),
        ("from src.services.errors import ServiceError", "src.ui", False),
        ("from src.models.movie import Movie", "src.ui", False),
        ("from .movie_card import MovieCard", "src.ui", False),
        ("from ..services import errors", "src.ui", False),
        ("from src import services", "src.ui", False),
        ("import src.database_utils", "src.ui", False),
        ("from .. import movie_card", "src.ui.widgets", False),
        ("from .database import helper", "src.ui", False),
    ],
)
def test_database_import_detection(source, package, expected):
    tree = ast.parse(source)

    detected = any(
        _imports_database(node, package)
        for node in ast.walk(tree)
    )

    assert detected is expected


def test_ui_modules_do_not_import_database_layer():
    """Ensure no UI module directly imports the persistence layer."""
    violations = []

    for path in sorted(UI_ROOT.rglob("*.py")):
        tree = ast.parse(
            path.read_text(encoding="utf-8"),
            filename=str(path),
        )

        package = _get_package(path)

        for node in ast.walk(tree):
            if _imports_database(node, package):
                violations.append(
                    f"{path.relative_to(PROJECT_ROOT)}:{node.lineno}"
                )

    assert not violations, (
        "UI modules import the database layer at:\n"
        + "\n".join(violations)
    )
