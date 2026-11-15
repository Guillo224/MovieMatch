# Cross-Platform Verification (Issue #29)

Requirements: NFR-02 (Performance) and the course requirement that the
application runs on Windows and Ubuntu/WSL2. Docker is optional and not
covered here.

This document records, for each environment, the test suite result, the
recommendation benchmark against NFR-02, the manual GUI checklist, and every
environment-specific defect or setup difference found. The reference numbers
for the benchmark are in [performance_baseline.md](performance_baseline.md)
(#20 baseline and #21 re-measurement).

## Summary

| Environment | Python | Tests | Benchmark vs NFR-02 | GUI flows |
|---|---|---|---|---|
| Windows 11 | 3.14.0 | 353 passed, 1 xfailed | Passes (warm 1.2 ms, cold 222 ms; bound 0.5 s) | Passed, with the findings below; More Like This blocked |
| Ubuntu 26.04 on WSL2 | 3.14.0 | 353 passed, 1 xfailed | Passes (warm 0.8 ms, cold 138 ms; bound 0.5 s) | Passed, with the findings below; More Like This blocked |

No defect found is specific to one environment: every finding comes from the
code, the data or the setup, and the ones that could be checked on both
environments behave the same way. The differences between the environments are
in setup (Python installation, package versions, Qt system libraries) and in
speed (Ubuntu/WSL2 is faster), not in behaviour.

## Windows 11

### Environment

| Item | Value |
|---|---|
| OS | Windows 11 Home, build 10.0.26200.9711 (x64) |
| CPU | AMD Ryzen AI 9 365 (same machine as the #20 and #21 measurements) |
| Python | 3.14.0, project `.venv` |
| PyQt6 / Qt | 6.11.0 / 6.11.0 |
| NumPy | 2.5.3 |
| Commit | `81becc2` (#29 branch with `main` merged in: #21, #25, #30 and the watchlist GUI) |
| Dataset | `data/movies.db` and `assets/posters/` from the #11 archive |

### Test suite

`python -m pytest -q` on 2026-11-14: **353 passed, 1 xfailed**, 0 failed,
0 skipped. The tests that need the real catalog (`data/movies.db`) ran, so
none were skipped.

The expected failure is
`tests/test_repository_integrity.py::test_rating_must_be_a_half_star_step`,
added in #30 to document a known low-priority defect: `RatingRepository`
accepts ratings that are not half-star steps (e.g. 3.27). `RatingService`
already rejects them, so users cannot reach it.

### GUI checklist

Run manually with `python -m src.main` on 2026-11-13.

| Flow | Result | Notes |
|---|---|---|
| Register a new account (success, duplicate username, mismatched/empty passwords) | Pass | |
| Login (correct credentials, wrong password, unknown username) | Pass | Except accounts with a legacy hash, see [W-1](#w-1-invalid-salt-on-accounts-with-a-legacy-pbkdf2-hash) |
| Onboarding: pick genres, rate 5 movies, remove a rating, finish later and resume | Pass | Genre list includes IMAX and "(no genres listed)", see [W-2](#w-2-imax-and-no-genres-listed-shown-in-the-onboarding-genre-list) |
| Catalog search: title, genre filter, paging, no results, `' OR '1'='1` | Pass | The injection string does not return the full catalog |
| Movie details: poster, year, synopsis, genres, cast; movies with missing poster/synopsis | Pass | |
| Rating: no selection warning, save, reopen, update | Pass | |
| Watchlist: add, remove, persists after logout/login | Pass | |
| Account: back to catalog, log out, delete with wrong and correct password | Pass | |
| Personalized recommendations | Pass | Checked on 2026-11-14 after #25: the page shows 10 movies that match the genres the user rated |
| Popular recommendations (user without 5 ratings) | Pass | Checked on 2026-11-15: a new account with fewer than 5 ratings shows the Popular list |
| More Like This | **Blocked** | Not connected to the GUI: `get_similar_movies` has no caller in `src/main.py` or `src/ui/`. Integration pending in Sprint 4. Covered by the service tests and the benchmark |

No Python traceback appeared in the terminal and no dialog showed a stack trace
during the checklist.

### Findings

None of these is specific to Windows: all three come from the code or the data.
W-1 was reproduced on Ubuntu/WSL2 and W-3 was confirmed there. W-2 comes from
the shared database and the same UI code, so the genre list is the same on both
environments.

#### W-1: "Invalid salt" on accounts with a legacy PBKDF2 hash

- **Severity:** Medium.
- **Symptom:** logging in with an account created before the switch to bcrypt
  shows a "Login Error" warning with the text "Invalid salt", whatever password
  is typed.
- **Cause:** until commit `ab59ef6` (2026-10-11) `AuthService` stored a
  PBKDF2-SHA256 hash in hex plus a separate salt. The current code passes the
  stored value to `bcrypt.checkpw`, which raises `ValueError("Invalid salt")`
  for anything that is not a bcrypt hash. Existing rows were never migrated.
- **Why the raw message reaches the user:** `login_user` re-raises every
  `ValueError` unchanged (`except ValueError: raise`), so the library error is
  treated as a user error and `LoginWindow` shows `str(error)` in a warning.
  This breaks the error contract (system faults should be a `RuntimeError`
  with a generic message). It also lets someone tell that the username exists,
  because an unknown username gets "Invalid username or password." instead.
- **Ubuntu/WSL2:** reproduced with the same account on the copied database:
  the same "Invalid salt" warning appears. It is not platform-specific.
- **Scope:** only local databases that still have accounts created before
  2026-10-11. The archive distributed in #11 has empty `users`, `ratings`
  and `watchlist` tables, so teammates who set up from it are not affected.
- **Workaround:** register a new account.
- **Suggested fix:** treat a hash that bcrypt cannot read as a failed login,
  or wrap it as `RuntimeError`, and add a test with a non-bcrypt hash. Legacy
  rows need a reset or removal.

#### W-2: IMAX and "(no genres listed)" shown in the onboarding genre list

- **Severity:** Low.
- **Symptom:** the onboarding screen (and the catalog genre filter) lists all
  20 genres from the `genres` table, including "IMAX" and "(no genres listed)".
- **Why it matters:** both are excluded from the recommendation feature
  vectors (`EXCLUDED_GENRES` in `src/recommendation/feature_vectors.py`), so
  a user who picks only these as favourites gets no effect on their
  recommendations.
- **Location:** `MovieRepository.get_all_genres()` returns every genre, and
  `src/main.py` passes it to `OnboardingWindow` unfiltered. This matches the
  #20 data contract (the UI decides what to show), so the fix is a UI decision.

#### W-3: `ResourceWarning: unclosed database` from a test connection that is never closed

- **Severity:** Low. Test code only; the application is not affected.
- **Symptom:** on commit `7b8d9d2` the Windows suite reported
  `ResourceWarning: unclosed database`, shown at `conn.executescript(f.read())`
  in `db/db_init.py:68` during
  `tests/test_watchlist_service.py::test_adding_twice_does_not_duplicate`.
- **Cause:** that line is only where Python's garbage collector happened to
  close the connection, not where it was opened. Tracing the allocation on
  Ubuntu/WSL2 (`PYTHONTRACEMALLOC=40`) shows the connection is opened in
  `tests/test_user_repository.py:19` with `with sqlite3.connect(database) as
  connection:`. A `sqlite3` connection used as a context manager commits or
  rolls back but never closes. No other code opens a connection this way;
  `src/database/connection.py` closes its connections explicitly.
- **Behaviour on commit `81becc2`:** with default pytest settings the warning
  no longer appears on either platform, because garbage collection now runs at
  a different point. With `-W default::ResourceWarning` it appears once, at
  the end of the session, on both Windows and Ubuntu/WSL2. It is not
  platform-specific.
- **Why it matters:** on Windows an open SQLite connection keeps the file
  locked, so a leaked connection can make deleting a test's `tmp_path`
  database fail.
- **Suggested fix:** close the connection in the test
  (`contextlib.closing(sqlite3.connect(...))` or an explicit `close()`).

### Coverage

Measured with pytest-cov 7.1.0 on commit `81becc2`
(`python -m pytest --cov=src`, 353 passed, 1 xfailed).

| Scope | Statements | Missed | Coverage |
|---|---:|---:|---:|
| All of `src/` | 2,262 | 702 | **69.0%** |
| `src/` excluding `main.py` and the data pipeline scripts | 1,592 | 179 | **88.8%** |

The excluded files are `src/main.py` (the composition root, 0%) and the
one-time data pipeline scripts `data_loader.py`, `dataset_packaging.py`,
`tmdb_enrichment.py` and `tmdb_reconciliation.py`. The tests do not run them,
and the app does not use them at run time.

By layer: services 96.2%, recommendation 96.1%, database 92.7%, ui 81.5%,
validation 94.3%, models 100%. The new `recommendations_window.py` (#25) is at
95%. `login_window.py` and `register_window.py` still have no GUI tests (0%).

## Ubuntu/WSL2

### Environment

Same laptop as the Windows run. WSL2 gives the Linux VM 20 logical CPUs and
about 9 GB of RAM.

| Item | Value |
|---|---|
| Distribution | Ubuntu 26.04.1 LTS, x86_64 |
| WSL / kernel / WSLg | WSL 3.0.5, kernel 6.18.58.1-microsoft-standard-WSL2, WSLg 1.0.79 |
| Python | 3.14.0, installed with uv 0.13.8, project `.venv` |
| PyQt6 / Qt | 6.12.1 / 6.12.0 |
| NumPy | 2.5.4 |
| Commit | `998f730`, cloned from the Windows checkout (same code as `81becc2`; only `docs/` differs) |
| Dataset | `data/movies.db` and `assets/posters/` copied from the Windows checkout; SHA-256 of the database and of all 15,855 posters match |

### Setup differences from Windows

- **Repository location:** cloned into the Linux home directory
  (`~/coen3410-project`), not under `/mnt/c`. Reading files across the
  Windows/Linux boundary is slow: copying the 345 MB dataset from `/mnt/c`
  took 89 s.
- **Python:** Ubuntu 26.04 ships Python 3.14.4. To match Windows exactly,
  3.14.0 was installed with `uv python install 3.14.0` and the virtual
  environment created with `uv venv --seed --python 3.14.0 .venv`. The
  dependencies were then installed with
  `python -m pip install -r requirements-dev.txt`, as on Windows.
- **Package versions:** the requirements files pin no versions, so a fresh
  install got newer releases than the Windows `.venv` (see
  [U-1](#u-1-requirements-are-not-pinned-so-each-environment-gets-different-versions)).
  They were kept as installed, as the realistic fresh-install case.

  | Package | Windows | Ubuntu/WSL2 |
  |---|---|---|
  | PyQt6 / PyQt6-Qt6 | 6.11.0 / 6.11.2 | 6.12.1 / 6.12.0 |
  | NumPy | 2.5.3 | 2.5.4 |
  | pandas | 3.0.6 | 3.1.1 |
  | pytest | 9.1.1 | 9.2.0 |
  | bcrypt, pytest-qt, requests | 5.0.0, 4.5.0, 2.34.2 | same |

- **Qt display platform:** WSLg provides both Wayland and X11. With no
  `QT_QPA_PLATFORM` set, Qt uses **Wayland**, and a window opened before any
  extra library was installed. The X11 plugin (`xcb`) failed to load
  ("xcb-cursor0 or libxcb-cursor0 is needed to load the Qt xcb platform
  plugin") until the libraries below were installed.
- **System libraries:** the CI list (`libgl1 libegl1 libopengl0 libglib2.0-0
  libxkbcommon0 libdbus-1-3`) was installed. All were already present except
  `libopengl0`. On Ubuntu 26.04 `libglib2.0-0` is packaged as
  `libglib2.0-0t64`; installing it upgraded GLib from 2.88.0-1 to the
  2.88.0-1ubuntu0.1 security update. Libraries newly installed:

  | Package | Needed for |
  |---|---|
  | `libopengl0` | CI list. Not needed by Qt's core libraries or platform plugins |
  | `libxcb-cursor0`, `libxkbcommon-x11-0`, `libxcb-icccm4`, `libxcb-util1`, `libxcb-image0`, `libxcb-keysyms1`, `libxcb-render-util0`, `libxcb-shape0`, `libxcb-xkb1` | The `xcb` (X11) platform plugin only. Not needed for the default Wayland platform |

### Test suite

`python -m pytest -q` on 2026-11-15, default Qt platform (Wayland):
**353 passed, 1 xfailed**, 0 failed, 0 skipped. This is the same result as
Windows, including the expected failure for the half-star rating defect. The
suite ran in about 5 s, against about 16 s on Windows.

The `ResourceWarning` from [W-3](#w-3-resourcewarning-unclosed-database-from-a-test-connection-that-is-never-closed)
does not appear with default settings. With `-W default::ResourceWarning` it
appears once at the end of the session, the same as on Windows.

### GUI checklist

Run manually with `python -m src.main` on 2026-11-15, under WSLg with the
default Qt platform (Wayland).

| Flow | Result | Notes |
|---|---|---|
| Register a new account (success, duplicate username, mismatched/empty passwords) | Pass | |
| Login (correct credentials, wrong password, unknown username) | Pass | The legacy account shows "Invalid salt", as on Windows ([W-1](#w-1-invalid-salt-on-accounts-with-a-legacy-pbkdf2-hash)) |
| Onboarding: pick genres, rate 5 movies, remove a rating, finish later and resume | Pass | Onboarding is only marked complete by Finish, see [U-4](#u-4-onboarding-is-only-completed-by-finish-not-by-having-5-ratings) |
| Catalog search: title, genre filter, paging, no results, `' OR '1'='1` | Pass | |
| Movie details: poster, year, synopsis, genres, cast; movies with missing poster/synopsis | Pass | |
| Rating: no selection warning, save, reopen, update | Pass | |
| Watchlist: add, remove, persists after logout/login | Pass | |
| Account: back to catalog, log out, delete with wrong and correct password | Pass | |
| Personalized recommendations | Pass | |
| Popular recommendations (user without 5 ratings) | Pass | |
| More Like This | **Blocked** | Not connected to the GUI, same as on Windows. Integration pending in Sprint 4 |
| Navigation between screens | Pass, with a defect | The movie detail window stays open after leaving the screen it was opened from, see [U-2](#u-2-the-movie-detail-window-stays-open-after-navigating-away) |

### Findings

#### U-1: Requirements are not pinned, so each environment gets different versions

- **Severity:** Low (reproducibility).
- **Symptom:** `requirements.txt` and `requirements-dev.txt` list packages
  without versions. Installing them on 2026-11-15 gave PyQt6 6.12.1, NumPy
  2.5.4, pandas 3.1.1 and pytest 9.2.0, while the Windows `.venv` has 6.11.0,
  2.5.3, 3.0.6 and 9.1.1.
- **Why it matters:** each teammate, each environment and each CI run can test
  a different set of libraries. A new release of PyQt6, NumPy or pandas could
  change behaviour or break the build without any change to our code, and a
  failure on one machine may not reproduce on another.
- **Suggested fix (Sprint 4):** pin exact versions (for example from
  `pip freeze` of a known-good environment) in `requirements.txt` and
  `requirements-dev.txt`, and update them on purpose when needed.

#### U-2: The movie detail window stays open after navigating away

- **Severity:** Low (usability; no data is affected).
- **Symptom:** found on Ubuntu/WSL2. After opening a movie from the catalog or
  the recommendations page, the detail window stays open and visible when the
  user goes to Recommendations, back to the catalog, or to My Account. It only
  closes on log out.
- **Not Wayland-specific:** `src/main.py` was driven through the same
  navigation offscreen on Windows and on Wayland under WSLg, and both report
  the same visible windows after every step. `MovieDetailWindow` stays visible
  in all of them until log out. Every other window is hidden correctly.
- **Cause:** `show_login` is the only navigation function in `src/main.py` that
  hides `detail_window`. `show_catalog`, `show_recommendations` and
  `show_account` hide the other windows but not this one.
- **Why it may be more noticeable on Ubuntu/WSL2:** under Wayland the
  compositor places every window and decides which one is in front;
  applications normally cannot move or raise their own windows, so calls like
  `raise_()` and `activateWindow()` in `show_recommendations` usually have no
  effect. On Windows a newly shown window usually comes to the front and can
  cover the detail window, so the defect is the same but easier to miss.
- **Suggested fix:** hide `detail_window` in `show_catalog`,
  `show_recommendations` and `show_account` (or whenever the screen it was
  opened from is left), and add a navigation test that checks which windows
  are visible after each step.

#### U-3: `created_at` is `NULL` for new users on older databases

- **Severity:** Low.
- **Symptom:** accounts registered during this verification have
  `created_at = NULL`, on both environments' copies of the database.
- **Cause:** `db/schema.sql` declares
  `created_at TEXT NOT NULL DEFAULT (datetime('now'))`, but that only applies to
  databases created from scratch. On a database created before the column
  existed, the migration in `db/db_init.py` adds it with
  `ALTER TABLE users ADD COLUMN created_at TEXT`, without a default (SQLite does
  not allow a non-constant default in `ADD COLUMN`). `UserRepository` does not
  set it when inserting, so every new user gets `NULL`. The database in the #11
  archive is one of these older databases.
- **Why it matters:** the creation date cannot be relied on, and the
  `NOT NULL` in the schema is not true for these databases.
- **Suggested fix:** set `created_at` explicitly when inserting a user (for
  example `datetime('now')` in the `INSERT`), and backfill existing `NULL` rows.

#### U-4: Onboarding is only completed by Finish, not by having 5 ratings

- **Severity:** Low (usability). The code works as designed.
- **What was observed:** a new user rated 5 movies during onboarding and then
  logged out without pressing Finish. At the next login onboarding appeared
  again. After Finish was pressed, later logins went straight to the catalog.
- **Why:** ratings are saved as soon as they are picked, but
  `onboarding_complete` is only set by Finish (`submit_onboarding_ratings` in
  `src/main.py`), and only when favourite genres are saved and the user has at
  least 5 ratings. "Finish Later" opens the catalog without changing it, and
  every login sends a user with `onboarding_complete = 0` back to onboarding.
  The database is consistent with this: the user's first 5 ratings were saved
  during onboarding, and `onboarding_complete` is now 1. The time the flag was
  set is not recorded, so the exact order of steps cannot be confirmed from
  the data.
- **Why it matters:** a user who already meets both requirements is asked to
  onboard again on every login until they press Finish, which can look like
  their progress was lost.
- **Suggested fix (team decision):** mark onboarding complete as soon as both
  requirements are met, or show a message that Finish is still needed.

## Recommendation benchmark

Run with `python -m scripts.benchmark_recommendations` (median of 7 repeats,
n=10, 15,947 movies in the feature matrix) and compared against the #21
results from [performance_baseline.md](performance_baseline.md).

| Scenario | #21 (Windows) | Windows | Windows vs #21 | Ubuntu/WSL2 | Ubuntu/WSL2 vs Windows |
|---|---:|---:|---:|---:|---:|
| (a) Personalized, cold (builds the matrix) | 222.39 ms | 222.25 ms | −0.1% | 138.37 ms | −38% |
| (b) Personalized, warm | 1.26 ms | 1.23 ms | −2.4% | 0.80 ms | −35% |
| (c) Popular | 9.85 ms | 9.47 ms | −3.9% | 4.32 ms | −54% |
| (d) More Like This, warm | 0.37 ms | 0.35 ms | −5.4% | 0.31 ms | −11% |

### Windows run

- **Date and commit:** 2026-11-14, commit `81becc2` (#29 branch with `main`
  merged in, which includes the recommendations GUI from #25 and the
  case-insensitive username index from #30). Neither change touches
  `src/recommendation/` or `RecommendationService`.
- **Conditions:** same laptop as #20 and #21 (AMD Ryzen AI 9 365), on AC power,
  Windows power mode "Best performance", heavy applications closed. Total CPU
  load before the run was 1–4%, and the WSL2 virtual machine was running but
  idle.
- **Repeatability:** a second run straight after gave 214.74 ms (a),
  1.25 ms (b), 9.77 ms (c) and 0.35 ms (d), all within 4% of the first run.
  The first run's cold maximum (331.06 ms) is a single slow repeat; its median
  is not affected.
- **Cleanup:** the temporary `__bench_*` user was removed after each run.

All four scenarios are within about 5% of #21, which is the same run-to-run
noise seen between #20 and #21. The changes merged since #21 did not change
recommendation performance on Windows.

### Ubuntu/WSL2 run

- **Date and commit:** 2026-11-15, commit `998f730` (same code as the Windows
  run).
- **Conditions:** same laptop, on AC power, Windows power mode "Best
  performance", Windows CPU load 2–5% before the run. Python 3.14.0 and
  NumPy 2.5.4 (Windows: 2.5.3).
- **Repeatability:** a second run straight after gave 146.50 ms (a),
  0.82 ms (b), 4.39 ms (c) and 0.32 ms (d), all within 6% of the first run.
- **Cleanup:** the temporary `__bench_*` user was removed after each run.
- **Note:** the script prints `CPU: unknown` on Linux because
  `platform.processor()` returns an empty string there. It is the same
  processor as the Windows run.

Ubuntu/WSL2 is faster than Windows in every scenario. The gap is largest where
the scenario reads from SQLite (Popular −54%, cold −38%, warm −35%) and
smallest for More Like This (−11%), which only works on the cached matrix.
This points to file and SQLite access being faster on the Linux file system
(ext4) than on Windows (NTFS), rather than to the
recommendation code. The cause was not measured separately.

### Evaluation against NFR-02

On both environments every scenario is far below the 0.5 s bound used for
NFR-02 (see [performance_baseline.md](performance_baseline.md)):

| Scenario | Windows | Ubuntu/WSL2 | Below the bound by |
|---|---:|---:|---|
| (a) Personalized, cold | 222 ms | 138 ms | about 2× to 3.5× |
| (b) Personalized, warm | 1.2 ms | 0.8 ms | about 400× to 600× |
| (c) Popular | 9.5 ms | 4.3 ms | about 50× to 115× |
| (d) More Like This, warm | 0.35 ms | 0.31 ms | about 1,400× to 1,600× |

The cold call is paid once per session, on the first personalized or More
Like This call, while the matrix is built.

**Result: passes NFR-02 on Windows and on Ubuntu/WSL2.**

### Recommendation correctness

#21 did not change the ranking code (`cosine_scores`, `top_n`), and every
recommendation test passes on both environments (353 passed, 1 xfailed). The
results were also checked against the design in
[recommendation_engine.md](recommendation_engine.md):

- **Scores match hand-calculated values.** In `tests/test_recommendation.py`,
  `test_profile_is_rating_weighted_average` checks each genre weight against
  the value worked out by hand (for example Horror = (5.0 + 4.5) / total
  rating), and `test_identical_genres_score_one` checks that the same genres
  score exactly 1.0 and no genre in common scores 0.0.
  `test_scores_one_per_movie_between_zero_and_one` and
  `test_results_are_sorted_by_score` cover the range and the order.
- **Rated movies are never recommended.** In the personalized path,
  `get_recommendations` → `recommend_from_ratings` passes the user's rated
  movie IDs to `top_n(..., exclude_ids=ratings.keys())`, which removes them
  before taking the top n. The Popular fallback does the same with
  `popular(n, exclude_ids=rated_ids)`, and More Like This leaves out the
  selected movie. Tests that cover it:
  - `tests/test_recommendation.py::test_rated_movies_are_never_recommended`
  - `tests/test_recommendation_service.py::test_rated_and_ineligible_movies_are_not_recommended`
  - `tests/test_recommendation_service.py::test_onboarding_picks_work_without_saved_ratings`
  - `tests/test_recommendation_entry_point.py::test_personalized_results_exclude_rated_movies`
  - `tests/test_recommendation_entry_point.py::test_popular_for_incomplete_onboarding_excludes_rated_movies`
  - `tests/test_recommendation_entry_point.py::test_unusable_ratings_fall_back_to_popular_without_rated_movies`
  - `tests/test_recommendation_entry_point.py::test_everything_rated_returns_an_empty_popular_result`
  - `tests/test_recommendation_popular.py::test_popular_skips_excluded_movies_and_still_returns_n`
  - `tests/test_rating_recommendation_flow.py::test_another_users_ratings_do_not_exclude_movies`
    (only the user's own ratings are excluded)

  On the real catalog (Ubuntu/WSL2 database, a user with 7 ratings), none of
  the 7 rated movies appear in the top 10 returned by `get_recommendations`.
  The full ranking has 15,940 movies, exactly the 15,947 in the matrix minus
  the 7 rated ones.
- **Ties keep a stable order, most rated first.**
  `tests/test_recommendation.py::test_ties_are_broken_by_rating_count` checks
  it with the input order reversed. On the real catalog, for the same user
  with 6 ratings, places 2 to 10 were all part of a 13-way tie at a score of
  0.832314, listed by rating count from 40,550 down to 995.
- **Low ratings count less.** For the same user, a 2.0 rating raised its
  genres (Drama, Romance) by 0.079 each in the profile, less than a higher
  rating would.

#### Known design limitations (for Sprint 4)

These are consequences of the content-based design, not defects:

- **Low ratings reduce a genre's weight but never reverse it.** The profile
  is a weighted average with the rating as the weight (0.5 to 5.0, always
  positive), so a movie the user disliked still pulls the profile toward its
  genres, just less (documented in
  [recommendation_engine.md](recommendation_engine.md)). Centring the
  ratings on the user's own average (rating minus average) would let a low
  rating push the profile away.
- **Favourite genres from onboarding do not affect personalized results.** The
  profile is built only from ratings; `user_favorite_genres` is only used to
  choose the movies shown on the onboarding rating screen. In the example
  above, Crime, Romance and Western were favourites, but no Crime or Western
  movie reached the top 10.
- **With only 18 genre dimensions, ties are frequent and popularity decides
  them.** Many movies share the same set of genres and therefore the same
  score, so the top 10 is often "the most rated movies with the best-matching
  genre combination". Popularity only breaks exact ties: in the example a
  movie with 471 ratings ranked first because one extra genre gave it a score
  0.001 higher than The Fifth Element (40,550 ratings).
