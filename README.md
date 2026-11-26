# MovieMatch

MovieMatch is a desktop movie recommendation application that
helps users discover movies based on their ratings, favorite
genres, and movie metadata.

Built with Python, PyQt6, and SQLite, MovieMatch provides a
personalized movie discovery experience with an integrated
catalog, recommendation engine, rating system, watchlist,
and account management interface.

![MovieMatch Logo](assets/app_logo.jpg)

## Features

- Secure user registration and authentication using bcrypt.
- Movie catalog with title searches, genre filtering, and pagination.
- Detailed movie information, posters, cast, and synopsis.
- Personalized movie recommendations.
- Popular-movie recommendations.
- Similar-movie discovery.
- Favorite-genre and movie-rating onboarding.
- Personal movie ratings from 0.5 to 5.0 stars.
- Persistent movie watchlists.
- Personal account dashboard with saved-movie statistics.
- Password-confirmed account deletion.
- Consistent dark graphical interface.
- Keyboard navigation and accessible controls.


## Team

- Gabriela Feliz Villarubia (Y00629383) — User Management, Authentication, Testing
- Guillermo L. Rivera Matos (Y00632412) — Movie Catalog, Recommendation Engine, Repository Setup
- Pablo A. Rodríguez Ramos (Y00632424) — Requirements, Rating System, Watchlist

## Tech Stack

| Technology | Purpose |
|---|---|
| Python 3.14 | Application development |
| PyQt6 | Desktop graphical user interface |
| SQLite | Persistent application data |
| bcrypt | Password hashing and verification |
| pandas | Dataset processing |
| Pillow | Image processing |
| MovieLens ml-32m | Movie and rating dataset |
| TMDB API | Movie metadata and poster enrichment |
| pytest | Automated testing |
| pytest-qt | GUI interaction testing |
| GitLab CI | Continuous integration |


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

MovieMatch uses pytest and pytest-qt for automated unit,
integration, architecture, and GUI regression testing.

Install the development dependencies:

```bash
pip install -r requirements-dev.txt
```

Run the complete test suite from the project root:

```bash
python -m pytest -q
```

### Test Coverage

The automated test suite verifies:

- User registration and authentication.
- Password validation and security.
- Database repositories and persistence.
- Service-layer behavior and exception handling.
- Movie catalog searches and genre filtering.
- Movie details and poster rendering.
- Personalized and popular recommendations.
- Rating and watchlist operations.
- User onboarding and preference management.
- Account management and deletion.
- Keyboard accessibility and GUI navigation.
- Application architecture boundaries.

### Verification Status

Following the Phase 3 GUI redesign:

| Verification | Result |
|---|---|
| Pre-redesign regression baseline | 637 passed |
| Targeted GUI regression | 173 passed |
| Full redesign regression | 667 passed |
| Git whitespace validation | Passed |

These results represent local verification of the GUI redesign
branch. GitLab CI provides additional automated verification
before changes are merged into the main branch.


## Current Implementation Status

MovieMatch's core application functionality has been implemented
and integrated throughout the development milestones.

| Component | Status |
|---|---|
| User registration and authentication | Implemented |
| Movie catalog | Implemented |
| Movie details | Implemented |
| Rating system | Implemented |
| Watchlist management | Implemented |
| Preference onboarding | Implemented |
| Personalized recommendations | Implemented |
| Popular recommendations | Implemented |
| Similar-movie recommendations | Implemented |
| Keyboard accessibility | Implemented |
| Account management | Implemented |
| GUI redesign | Implemented; pending final integration review |
| Automated testing | Implemented |
| Continuous integration | Implemented |

## Project Documentation

Additional technical documentation is available in the `docs/`
directory.

- [System Architecture](docs/architecture.md)
- [Database Schema Design](docs/schema_design.md)
- [Recommendation Engine](docs/recommendation_engine.md)
- [Performance Baseline](docs/performance_baseline.md)
- [Refactoring Log](docs/refactoring-log.md)
- [Cross-Platform Verification](docs/cross-platform-verification.md)

## Data Sources and Acknowledgments

This project uses the [MovieLens ml-32m](https://grouplens.org/datasets/movielens/32m/) dataset, provided by GroupLens Research. Please cite:

> F. Maxwell Harper and Joseph A. Konstan. 2015. The MovieLens Datasets: History and Context. ACM Transactions on Interactive Intelligent Systems (TiiS) 5, 4: 19:1–19:19.

This product uses the TMDB API but is not endorsed or certified by [TMDB](https://www.themoviedb.org/).