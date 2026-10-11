# Movie Recommendation System

A desktop application that provides personalized movie recommendations based on user ratings, preferences, and movie metadata.

## Team

- Gabriela Feliz Villarubia (Y00629383) — User Management, Authentication, Testing
- Guillermo L. Rivera Matos (Y00632412) — Movie Catalog, Recommendation Engine, Repository Setup
- Pablo A. Rodríguez Ramos (Y00632424) — Requirements, Rating System, Watchlist

## Tech Stack

- Python
- PyQt6
- SQLite
- pandas
- Pillow
- MovieLens Dataset
- TMDB API
- GitLab CI

## Setup

### Prerequisites

- Python 3
- Git

### 1. Clone the repository

```bash
git clone <repository-url>
cd coen3410-project
```

### 2. Create and activate a virtual environment

**Windows:**

```bash
python -m venv .venv
.venv\Scripts\activate
```

**Linux/WSL2:**

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

The required packages are listed in `requirements.txt`.

### 4. Get the dataset assets

`data/movies.db` and `assets/posters/` are not stored in git (they're large binary files — see `.gitignore`). You'll receive a `moviematch-data-ml-32m.zip` archive from a teammate via shared drive.

1. Unzip it **at the project root** — it already contains `data/movies.db`, `assets/posters/...`, and `data/reports/` (no manual moving of files needed).
2. With the venv active, run:
   ```bash
   python -m src.dataset_packaging verify
   ```
   You should see `[PASS] manifest_verification: Local assets match the committed manifest.` If it fails, re-download the archive.
3. Optionally, also run `python -m src.dataset_packaging validate` to see the full per-check breakdown (row counts, TMDB mapping, poster health, etc.) — the archive bundles the report files needed for this to work on your copy, not just the dev team's.

### 5. Run the application

With the virtual environment activated, always run the app as a module from the project root — never by double-clicking `main.py` or using an editor's "Run" button directly on the file:

```bash
python -m src.main
```

**Why:** running `main.py` directly by file path makes Python treat `src/` as the root for imports instead of the project root, causing `No module named 'src'`. Running it as a module (`-m src.main`) keeps the project root as the import root, matching the absolute `src.…` imports used throughout the codebase.

The application currently opens to the login interface. New users can navigate to the registration interface to create an account and then return to the login screen.

### Troubleshooting

**`python` isn't found in Git Bash, even with the venv activated**

The terminal may be falling back to the Windows Store alias instead of using the venv's Python. Re-activating the venv fixes this by putting the venv's own `python.exe` first in `PATH`:

```bash
source .venv/Scripts/activate
```

**`pip install` fails on a package with a DLL load error**

This is usually a corrupted partial download from an unstable connection, not a real security block. Retry with a clean, forced reinstall:

```bash
pip install --force-reinstall --no-cache-dir <package>
```

### Regenerating the dataset (maintainers only)

Most contributors don't need this — see "4. Get the dataset assets" above instead. This is only for rebuilding `data/movies.db` and `assets/posters/` from scratch (e.g. after a change to the MovieLens/TMDB pipeline); it is not required to run the app.

Regenerating also requires a TMDB API read access token. Copy `.env.example` to `.env` at the project root and fill in `TMDB_READ_TOKEN` with your own token. `.env` is gitignored and must never be committed. This token is only used by the one-time regeneration scripts — the app itself never calls TMDB at runtime.

Download the **ml-32m** dataset from [grouplens.org/datasets/movielens/32m](https://grouplens.org/datasets/movielens/32m/) and extract it into `data/ml-32m/`.

> **Warning:** the zip often double-nests into `data/ml-32m/ml-32m/`. After extracting, make sure `movies.csv`, `ratings.csv`, `links.csv`, and `tags.csv` end up directly inside `data/ml-32m/` — not in a nested `ml-32m/ml-32m/` subfolder — or the app won't find them.

## Testing

Automated tests are implemented using pytest.

Run the complete test suite from the project root directory:

```bash
python -m pytest
```

The current authentication tests verify functionality including:

- SQLite database and user table creation
- User creation and retrieval
- User registration
- Duplicate username rejection
- Username and password validation
- Successful login
- Incorrect password rejection
- Unknown user rejection

## Current Implementation Status

The project is under active development.

Currently implemented functionality includes user registration and login, password hashing and salting, SQLite user persistence, authentication validation, exception handling, and PyQt6 navigation between the login and registration interfaces.

Movie catalog, rating, watchlist, and recommendation functionality will be integrated as development continues.

## Data Sources and Acknowledgments

This project uses the [MovieLens ml-32m](https://grouplens.org/datasets/movielens/32m/) dataset, provided by GroupLens Research. Please cite:

> F. Maxwell Harper and Joseph A. Konstan. 2015. The MovieLens Datasets: History and Context. ACM Transactions on Interactive Intelligent Systems (TiiS) 5, 4: 19:1–19:19.

This product uses the TMDB API but is not endorsed or certified by [TMDB](https://www.themoviedb.org/).