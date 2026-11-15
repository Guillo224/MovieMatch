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
| Windows 11 | 3.14.0 | 353 passed, 1 xfailed | Passes (warm 1.2 ms, cold 222 ms; bound 0.5 s) | Passed, with the findings below; Popular recommendations pending, More Like This blocked |
| Ubuntu/WSL2 | Pending | Pending | Pending | Pending |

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
| Popular recommendations (user without 5 ratings) | **Pending** | Manual check not done yet |
| More Like This | **Blocked** | Not connected to the GUI: `get_similar_movies` has no caller in `src/main.py` or `src/ui/`. Integration pending in Sprint 4. Covered by the service tests and the benchmark |

No Python traceback appeared in the terminal and no dialog showed a stack trace
during the checklist.

### Findings

None of these is specific to Windows: all three come from the code or the data
and are expected on Ubuntu/WSL2 too. That will be confirmed in the Ubuntu/WSL2
section.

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

#### W-3: `ResourceWarning: unclosed database` in `db/db_init.py:68`

- **Severity:** Low.
- **Symptom:** the test suite reports `ResourceWarning: unclosed database`
  at `conn.executescript(f.read())` in `db/db_init.py:68`, triggered during
  `tests/test_watchlist_service.py::test_adding_twice_does_not_duplicate`.
- **Why it matters:** a connection opened while applying the schema is not
  always closed. On Windows an open SQLite connection keeps the file locked,
  which can make deleting or replacing `data/movies.db` (or a test's
  `tmp_path` database) fail while the process is running.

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

> Pending.

### Environment

| Item | Value |
|---|---|
| Distribution / WSL version | |
| Python | |
| PyQt6 / Qt | |
| NumPy | |
| Commit | |

### Setup differences from Windows

<!-- Python version and how it was installed, system libraries PyQt6 needed,
     where the repository and dataset were placed. -->

### Test suite

### GUI checklist

### Findings

## Recommendation benchmark

Run with `python -m scripts.benchmark_recommendations` (median of 7 repeats,
n=10, 15,947 movies in the feature matrix) and compared against the #21
results from [performance_baseline.md](performance_baseline.md). Ubuntu/WSL2
is pending.

| Scenario | #21 (Windows) | Windows | Windows vs #21 | Ubuntu/WSL2 |
|---|---:|---:|---:|---:|
| (a) Personalized, cold (builds the matrix) | 222.39 ms | 222.25 ms | −0.1% | |
| (b) Personalized, warm | 1.26 ms | 1.23 ms | −2.4% | |
| (c) Popular | 9.85 ms | 9.47 ms | −3.9% | |
| (d) More Like This, warm | 0.37 ms | 0.35 ms | −5.4% | |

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

### Evaluation against NFR-02

On Windows every scenario is far below the 0.5 s bound used for NFR-02
(see [performance_baseline.md](performance_baseline.md)):

- **(b) Warm personalized** and **(d) More Like This** take about 1.2 ms and
  0.35 ms, which is about 400× and 1,400× below the bound.
- **(c) Popular** takes about 9.5 ms, about 50× below the bound.
- **(a) Cold** takes about 222 ms, under half the bound. It is paid once per
  session, on the first personalized or More Like This call, while the matrix
  is built.

**Result on Windows: passes NFR-02.**

### Recommendation correctness
