"""
config.py - Containerization-friendly path resolution (issue #11).

The dataset pipeline so far (data_loader.py, tmdb_reconciliation.py,
tmdb_enrichment.py) hardcodes "data/" and "assets/" relative to the working
directory. For validation/packaging we resolve the same defaults from
environment variables instead, so the data and assets directories can be
mounted as volumes in a container without touching code.
"""

import os
from pathlib import Path

DEFAULT_DATA_DIR = "data"
DEFAULT_ASSETS_DIR = "assets"
PLACEHOLDER_POSTER_FILENAME = "placeholder_poster.jpg"


def resolve_data_dir() -> Path:
    return Path(os.environ.get("MOVIEMATCH_DATA_DIR", DEFAULT_DATA_DIR))


def resolve_assets_dir() -> Path:
    return Path(os.environ.get("MOVIEMATCH_ASSETS_DIR", DEFAULT_ASSETS_DIR))


def resolve_placeholder_poster_path() -> Path:
    """The local "no poster" image (FR-07): tracked in git directly under
    assets/, not assets/posters/ (gitignored, TMDB-downloaded only) - so it's
    always available without the dataset zip."""
    return resolve_assets_dir() / PLACEHOLDER_POSTER_FILENAME
