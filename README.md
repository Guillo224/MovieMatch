
# MovieMatch

![MovieMatch Logo](assets/app_logo.jpg)

MovieMatch is a desktop movie recommendation system that runs fully
offline. Built with Python, PyQt6, and SQLite, it helps users discover
movies based on their ratings, favorite genres, and personal preferences.

The recommendation engine uses content-based filtering through cosine
similarity over movie genres, built from the user's own taste profile.

The catalog uses the MovieLens ml-32m dataset (87,585 movies), enriched
with posters, synopses, and cast information from TMDB. All assets are
preloaded, and the application never calls an online API during normal
operation.

## Team

- Gabriela Feliz Villarubia (Y00629383) — User Management, Authentication, Testing
- Guillermo L. Rivera Matos (Y00632412) — Movie Catalog, Recommendation Engine, Repository Setup
- Pablo A. Rodríguez Ramos (Y00632424) — Requirements, Rating System, Watchlist

Repository: <https://gitlab.com/coen3410-group03/coen3410-project>

## Features

- **Accounts:** register, log in, log out, and delete your account.
  New passwords need at least 8 characters, an uppercase and a
  lowercase letter, a digit (0-9), and a symbol from `@ ! # $ % &`,
  and cannot be the same as the username. Passwords are hashed with
  bcrypt and can be shown or hidden while typing.
- **Onboarding:** select favorite genres and rate at least 5 movies
  to establish a personalized taste profile.
- **Catalog:** browse movies with pagination, title searches,
  and genre filtering.
- **Movie details:** view posters, synopses, cast, genres,
  release years, and average ratings.
- **Ratings:** rate movies from 0.5 to 5.0 stars in half-star
  increments. Rating a movie again replaces the previous rating.
- **Watchlist:** add or remove movies and browse the full saved
  movie collection.
- **Account dashboard:** view saved-movie statistics, browse a
  horizontal preview of up to six saved movies, and manage
  account settings.
- **Account security:** password-confirmed account deletion
  and automatic clearing of sensitive password fields when
  leaving or collapsing account settings.
- **Recommendations:** personalized recommendations based on
  ratings and favorite genres, with popular recommendations
  available when there is insufficient preference data.
- **More Like This:** discover movies similar to the selected movie.
- **Graphical interface:** consistent cinematic dark theme,
  centralized styling, reusable components, and improved
  visual organization.
- **Offline operation:** no internet connection or API token
  is required during normal application use.

### Keyboard Navigation

MovieMatch supports keyboard navigation throughout its primary
application workflows.

| Keyboard shortcut | Action |
|---|---|
| Tab / Shift+Tab | Navigate between interactive controls |
| Enter / Space | Activate focused buttons and movie cards |
| Enter in login form | Submit login credentials |
| Enter in registration form | Advance to the next field or submit registration |
| Ctrl+F | Focus the catalog search field |
| Enter in search field | Execute the catalog search |
| Up / Down | Navigate vertical movie collections |
| Left / Right | Navigate the account preview and similar movies |
| Home / End | Navigate to the first or last movie card |
| Arrow keys | Navigate the favorite-genre selection grid |
| Enter / Space on a genre | Toggle genre selection |
| Esc | Navigate back or close movie details |

The interface also provides:

- Visible keyboard focus indicators.
- Accessible control names and descriptions.
- Explicit keyboard focus ordering.
- Automatic scrolling to focused movie cards.
- Bounded navigation within movie collections.

Vertical movie navigation is available in the catalog,
recommendations, and full watchlist. Horizontal navigation
is available in the account dashboard preview and More Like This.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.13 / 3.14 | Application development |
| PyQt6 | Desktop graphical user interface |
| SQLite | Persistent application data |
| bcrypt | Password hashing and verification |
| pandas / NumPy | Dataset processing and recommendations |
| Pillow | Image processing |
| requests | Dataset enrichment requests |
| MovieLens ml-32m | Movie and rating dataset |
| TMDB API | Offline dataset enrichment |
| pytest | Automated testing |
| pytest-qt | GUI interaction testing |
| pytest-cov | Test coverage measurement |
| GitLab CI | Continuous integration |

## Tested platforms

| Operating system | Python | Terminal | Result |
|---|---|---|---|
| Windows 11 | 3.14.10 | Git Bash | Full test suite passing, GUI flow verified |
| Debian 13.7 (MATE, live USB) | 3.13.5 (system Python) | MATE Terminal | Full test suite passing (734 passed, 1 xfailed), GUI flow verified (2026-11-29) |

Both platforms were tested with the same data package and without source
code changes. The Debian run used main at commit 00210e0; the final
code-quality refactoring (!48) was merged afterwards and added no features.

## Requirements

- **Python 3.13 or 3.14** (the two versions tested above).
- **Git**.
- **Dependencies**, with pinned versions:
  - `requirements.txt` to run the app: PyQt6, pandas, NumPy, Pillow,
    bcrypt, requests.
  - `requirements-dev.txt` to run the tests: the above plus pytest,
    pytest-qt, pytest-cov, and Ruff.
- **The data package** `moviematch-data-ml-32m.zip` (about 292 MB,
  328 MB unzipped). It holds `data/movies.db` and `assets/posters/`,
  which are too large for git. See [step 4](#4-get-the-data).

## Installation

All commands run from the project root, the folder that contains
`README.md`.

### 1. Get the code

From the submission zip, unzip it and open a terminal in the project folder.

From GitLab:

```bash
git clone https://gitlab.com/coen3410-group03/coen3410-project.git
cd coen3410-project
```

### 2. Install system packages (Debian only)

```bash
sudo apt update
sudo apt install -y git python3-venv python3-pip libxcb-cursor0
```

`libxcb-cursor0` is needed by PyQt6 to open windows on Linux. Windows needs
nothing extra beyond Python and Git (Git for Windows includes Git Bash).

### 3. Create the virtual environment and install dependencies

**Windows 11 (Git Bash):**

```bash
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
```

**Debian 13:**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Activate the virtual environment again (the `source` line) every time you
open a new terminal. Once it is active, `python` works on both platforms.

### 4. Get the data

**(a) From the submission zip.** The data is already included in
`data/movies.db` and `assets/posters/`. Only check it:

```bash
python -m src.dataset_packaging verify
```

**(b) From a clone of the repository.** Download the data package from
[Google Drive](https://drive.google.com/file/d/1OgsTW6xeWG3QwqhKSVCisDgc-ZAeax5q/view?usp=sharing).

The browser saves it in your Downloads folder, so first **move it to the
project root** (the folder that contains `README.md`), then extract it
there. Replace `~/Downloads` with your browser's download folder if it is
different (for example `~/Descargas` on a Debian system in Spanish):

```bash
mv ~/Downloads/moviematch-data-ml-32m.zip .
python -m zipfile -e moviematch-data-ml-32m.zip .
python -m src.dataset_packaging verify
```

The archive already contains the `data/` and `assets/posters/` folders, so
no files need to be moved. If you extract it with a file manager instead
(for example "Extract All" on Windows), make sure it does not create an
extra `moviematch-data-ml-32m/` folder: `movies.db` must end up at
`data/movies.db`.

In both cases `verify` must print:

```text
[PASS] manifest_verification: Local assets match the committed manifest.
```

If it fails, download and extract the package again.
`python -m src.dataset_packaging validate` gives a full per-check report
(row counts, TMDB mapping, poster files, ...).

## Running the app

With the virtual environment active, from the project root:

```bash
python -m src.main
```

Always run it as a module (`-m src.main`). Running `src/main.py` by file path
(double-clicking it, or an editor's "Run" button on the file) makes Python
treat `src/` as the import root and fails with `No module named 'src'`.

By default, the app reads `data/movies.db` and `assets/posters/` from the
folder it is started from, so start it from the project root. To keep the
data somewhere else, set `MOVIEMATCH_DATA_ROOT` to the folder that contains
`data/` and `assets/`, for example:

```bash
MOVIEMATCH_DATA_ROOT=~/moviematch-data python -m src.main
```

## First use

The data package has **no user accounts**, so no login is provided:

1. On the login screen, click **Create a Free Account**.
2. Enter a username and password, then click **Create Account**.
3. Return to the login screen and sign in with your account.
4. Choose at least one favorite genre and click **Continue**.
5. Rate at least 5 movies and click **Finish**.
6. Browse the catalog, search for movies, or filter by genre.
7. Select **Recommendations** to discover personalized movies.
8. Select a movie to view its details, submit a rating, or add it
   to your watchlist.
9. Open **My Account** to view your saved-movie statistics and
   watchlist preview.
10. Select **View Full Watchlist** to browse your complete collection.
11. Select **Manage Account** to access account deletion settings,
    or **Log Out** to return to the login screen.

Users may leave onboarding through the available browse or finish-later
options. Onboarding remains incomplete until its requirements are met.
While it is incomplete, **Complete Onboarding** in the catalog opens the
pending step, and **Back to Genres** on the rating step returns to genre
selection with the saved genres checked.

Accounts, ratings, favorite genres, and watchlists are saved in
`data/movies.db`, so they persist after closing and reopening the app.

## Running the tests

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

With a coverage report:

```bash
python -m pytest -q --cov=src
```

The tests use temporary databases and never change `data/movies.db`. A few
tests also check the real catalog; they are skipped when `data/movies.db`
is not present.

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
- Dataset validation and packaging.

### Development Verification

| Development Stage | Regression Results |
|---|---:|
| Pre-redesign regression baseline | 637 passed |
| Targeted GUI regression | 173 passed |
| Full GUI redesign regression | 667 passed |
| Service refactoring and submission package regression | 642 passed |
| Integrated GUI and service regression | 672 passed |
| Pre-cleanup final integration baseline | 731 passed |
| Final code quality and regression audit | 734 passed |

### Final Quality Assurance Results

The final automated regression and static analysis audit was completed on November 29, 2026.

| Metric | Final Result |
|---|---:|
| Total collected tests | 738 |
| Passed | 734 |
| Skipped | 3 |
| Expected failures | 1 |
| Unexpected failures | 0 |
| Regression execution time | 80.03 seconds |
| Initial Ruff violations | 80 |
| Final reported Ruff violations | 0 |
| Git whitespace errors | 0 |

The final code quality audit addressed dead code, unused imports, redundant operations, exception handling, inconsistent code organization, and GUI test synchronization.

Three dataset-dependent tests were skipped because a populated movie database was unavailable at the expected location in the testing environment. One expected failure remains associated with repository-level half-star rating validation. This constraint is enforced by the service layer.

Three intentional, localized Ruff suppressions were retained to preserve established exception contracts and worker-thread error handling.

For a detailed record of the refactorings and their verification, see [Refactoring Log](docs/refactoring-log.md).

These results represent historical verification of the respective
development branches. GitLab CI provides additional automated
verification before changes are merged into the main branch.

## Known limitations

- **Onboarding requires rating 5 movies**, even if the user has not seen
  them: there is no "haven't seen it" option. The rating step suggests 40
  popular movies from the selected genres; **Back to Genres** lets the user
  pick other genres to get a different list. **Browse Catalog / Finish
  Later** lets the user leave, but onboarding stays incomplete until 5
  movies are rated.
- **Recommendations only use genres.** With 18 genres, many movies have the
  same genre combination and the same score. Ties go to the movie with more
  MovieLens ratings, so the list leans toward popular movies.
- **Low ratings never count against a genre.** A low rating gives its genres
  less weight in your profile, but it never pushes them away.
- **Only movies with at least 50 MovieLens ratings are recommended** (about
  16,000 of the 87,585 movies). Every movie can still be found in the catalog
  and rated.
- **The catalog is a fixed offline snapshot** of MovieLens ml-32m and TMDB.
  New movies, posters or synopses only arrive by rebuilding the data package.
- MovieLens metadata includes tags such as `IMAX` and `(no genres listed)`.
  They stay in the database, but the GUI hides them and the recommendation
  engine ignores them.

## Troubleshooting

**`python` isn't found in Git Bash, even with the venv activated**

The terminal may be falling back to the Windows Store alias instead of using
the venv's Python. Re-activating the venv fixes this by putting the venv's
own `python.exe` first in `PATH`:

```bash
source .venv/Scripts/activate
```

**A package fails to import with a DLL load error (Windows)**

If the message is `An Application Control policy has blocked this file`
(for example `DLL load failed while importing sip`), Windows Smart App
Control or another application control policy may be blocking a PyQt6 DLL.

Use a compatible development environment or consult the system
administrator before changing security settings. Disabling Smart App
Control is not recommended as a routine installation step, since some
Windows versions require a system reset to enable it again.

Other DLL load errors may result from a corrupted partial download
from an unstable connection. Retry with a clean, forced reinstall:

```bash
pip install --force-reinstall --no-cache-dir <package>
```

**The app does not open a window on Debian (`xcb` plugin error)**

Install the missing Qt dependency from
[step 2](#2-install-system-packages-debian-only):

```bash
sudo apt install -y libxcb-cursor0
```

## Maintainers: rebuilding and packaging the data

Most users don't need this. It is only for rebuilding `data/movies.db` and
`assets/posters/` from scratch (for example, after a change to the
MovieLens/TMDB pipeline), or for creating a new data package.

### Regenerating the dataset

Regenerating requires a TMDB API read access token. Copy `.env.example` to
`.env` at the project root and fill in `TMDB_READ_TOKEN` with your own token.

`.env` is gitignored and must never be committed. This token is only used by
the one-time regeneration scripts; the app itself never calls TMDB.

Download the **ml-32m** dataset from
[grouplens.org/datasets/movielens/32m](https://grouplens.org/datasets/movielens/32m/)
and extract it into `data/ml-32m/`.

> **Warning:** the zip often double-nests into `data/ml-32m/ml-32m/`. After
> extracting, make sure `movies.csv`, `ratings.csv`, `links.csv`, and
> `tags.csv` end up directly inside `data/ml-32m/`, not in a nested
> `ml-32m/ml-32m/` subfolder.

### Creating the data package

```bash
python -m src.dataset_packaging package
```

This validates the data first and stops if any check fails. Then it:

- writes `data/dist/moviematch-data-ml-32m.zip`;
- rewrites `data/manifest.json`, the only data file kept in git.

The packaged `movies.db` is a copy with all personal data removed: accounts,
ratings, watchlists and favorite genres. Your own `data/movies.db` is not
changed. The zip, `movies.db` and the posters are gitignored and must never
be committed.

## Project Documentation

Additional technical documentation is available in the `docs/`
directory.

- [System Architecture](docs/architecture.md)
- [Database Schema Design](docs/schema_design.md)
- [Recommendation Engine](docs/recommendation_engine.md)
- [Performance Baseline](docs/performance_baseline.md)
- [Refactoring Log](docs/refactoring-log.md)
- [Cross-Platform Verification](docs/cross-platform-verification.md)

## Data sources and acknowledgments

This project uses the [MovieLens ml-32m](https://grouplens.org/datasets/movielens/32m/)
dataset, provided by GroupLens Research. Please cite:

> F. Maxwell Harper and Joseph A. Konstan. 2015. The MovieLens Datasets: History and Context. ACM Transactions on Interactive Intelligent Systems (TiiS) 5, 4: 19:1–19:19.

This product uses the TMDB API but is not endorsed or certified by
[TMDB](https://www.themoviedb.org/).
