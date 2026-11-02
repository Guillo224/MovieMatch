# Recommendation Performance Baseline (Issue #20)

Requirement: NFR-02 (Performance).

This is the **reference measurement for #21 and #29**. Any optimization or
change to the recommendation engine should be measured again with the same
script and compared against the table below.

## Results

Measured on **2026-11-01** with `RecommendationService.get_recommendations(user_id, n=10)`
on the real ml-32m catalog (`data/movies.db`), 7 repeats per scenario.

| Scenario | Median (ms) | Min (ms) | Max (ms) |
|---|---:|---:|---:|
| (a) Personalized, cold (first call, builds the matrix) | 218.41 | 211.94 | 229.68 |
| (b) Personalized, warm (matrix cached) | 1.20 | 1.15 | 1.83 |
| (c) Popular fallback | 9.80 | 9.57 | 10.24 |

What each scenario measures:

- **(a) Cold**: a new `RecommendationService` and its first call. This loads
  every eligible movie from SQLite, builds and validates the feature matrix,
  and ranks. It happens once per session. From the second repeat on, the OS
  file cache already holds the database, so these numbers do not include a
  first read from disk.
- **(b) Warm**: later personalized calls on the same service. The matrix is
  cached; each call reads the user and their ratings from SQLite, builds the
  profile and ranks 15,947 movies.
- **(c) Popular**: a user whose onboarding is not complete. It never builds
  the matrix; each call runs one `get_popular_movies` query. It is slower than
  (b) because that query, with its genre subquery, runs on every call, while
  (b) works on the cached matrix.

All three are below the generous 0.5 s bound that
`test_real_catalog_recommendations_are_fast` uses for a warm recommendation.
Only (a) is long enough that the GUI may want a short loading state on the
first call.

## Environment

| | |
|---|---|
| Date | 2026-11-01 |
| Commit | `777660d` (run as `213ab06-dirty`, just before the script was committed; the only uncommitted file was the script itself, so the measured code is the same) |
| CPU | AMD Ryzen AI 9 365 (10 cores / 20 threads) |
| RAM | 24 GB LPDDR5X-7500 (19.6 GB visible to Windows; the rest is shared with the integrated GPU) |
| OS | Windows 11 Home (10.0.26200) |
| Python | 3.14.0 (CPython) |
| NumPy | 2.5.3 |
| Database | `data/movies.db`, 17.7 MB; 16,034 eligible movies, 15,947 in the feature matrix |

## How it was measured

```
python -m scripts.benchmark_recommendations
python -m scripts.benchmark_recommendations --repeats 9 --n 10
```

Run it from the project root, with `data/movies.db` in place (see issue #11).

- Each call is timed with `time.perf_counter`. The table reports the median,
  which is less affected by one slow run than the mean.
- The script creates a temporary user (`__bench_<random>`), marks its
  onboarding complete and saves five ratings on the five most-rated movies
  (5.0, 4.5, 4.0, 3.5, 3.0), like a user finishing FR-08. For (c) it sets
  `onboarding_complete` back to false.
- In a `finally` block it deletes the user. `ON DELETE CASCADE` removes the
  ratings, and saving a rating never changes the `movies` table. The only
  trace left is SQLite's `AUTOINCREMENT` counter for `users`, so the next real
  user gets a higher `user_id` (harmless).
- (b) and (c) each start with one untimed call, so the first timed call does
  not pay for anything the previous scenario left cold.
- The script is not a test: pytest does not collect it (its name does not
  start with `test_`) and CI never runs it, since CI has no `data/movies.db`.

## Comparing later runs

Timings depend on the machine and on what else is running. When #21 or #29
reports new numbers:

- Run on the same machine, plugged in, with nothing heavy in the background,
  or else re-measure this baseline first on the new machine.
- Compare medians, and look at (a) and (b) separately: a change can make the
  one-time load slower while making every later call faster.
- Record the new table with its date and commit in the issue or MR.
