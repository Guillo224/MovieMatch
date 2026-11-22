# Refactoring Log

Record of the refactorings made in the project, for the Final submission.

Each refactoring is a small, behavior-preserving change made while the test
suite passes, before the functional change it prepares. Add one row per
refactoring as it happens:

- **Name:** the refactoring applied (Extract Method, Rename, Move Method,
  Remove Dead Code, ...) and the issue it was part of.
- **Location:** file and function or class.
- **Before → after:** a short summary of the change.
- **Smell:** the code smell that triggered it.
- **Tests passed:** confirmation that the full suite passed after the change.

| Name | Location | Before → after | Smell | Tests passed |
|---|---|---|---|---|
| Extract Method (#21) | `scripts/benchmark_recommendations.py`, `run_benchmark` | 58-line function with user setup, three scenario loops and the cleanup check inline → `_create_benchmark_user`, `_measure_cold`, `_measure_warm`, `_measure_popular` and `_check_cleanup`; `run_benchmark` (26 lines) only wires them together | Long method (> 30 lines) | Yes: 291 passed. The script has no tests, so it was also run before and after: same three scenarios, comparable timings, no `__bench_` users left |
| Extract Method (#21) | `src/services/recommendation_service.py`: `get_recommendations`, `recommend_from_ratings`, `get_similar_movies`, `popular` | The same two-line `if n < 1: raise ValueError(...)` in four methods → one `_check_n(n)` helper with the same message. The check in `top_n` stays, since it guards the engine's own interface | Duplicated code | Yes: 291 passed |
| Extract Method (#21) | `src/services/recommendation_service.py`: `recommend_from_ratings`, `get_similar_movies` | The same `Recommendation(movie=self._movies[id], score=score)` list comprehension in both → one `_to_recommendations(ranked)` helper; `get_similar_movies` now filters out zero scores before calling it | Duplicated code | Yes: 291 passed |
| Extract Method (#21) | `src/services/recommendation_service.py`: `recommend_from_ratings`, `get_similar_movies` | Extracted duplicated `Recommendation(movie=self._movies[id], score=score)` list comprehensions into `_to_recommendations(ranked)` | Duplicated code | Yes: 291 passed |
| Extract Method (#21) | `src/services/recommendation_service.py`, `get_recommendations` | 40-line method with the user lookup, the personalized try/except and two copies of the Popular result inline → `_get_user`, `_personalized_items` and `_popular_result`; `get_recommendations` is now 22 lines with the same checks in the same order | Long method (> 30 lines), duplicated code | Yes: 296 passed |
| Extract Method (#21) | `scripts/benchmark_recommendations.py`, `run_benchmark` | Picks lookup and its check inline, one variable per scenario and a hand-written results dict → `_onboarding_picks(db_path)`, a `samples` dict summarized in one line. Done before adding the More Like This scenario, which would have pushed `run_benchmark` past 30 lines | Long method (> 30 lines) | Yes: 296 passed. Benchmark also run: same three scenarios, comparable timings, no `__bench_` users left |
| Extract Method (Watchlist/Catalog GUI) | `src/ui/movie_detail_window.py`, `_refresh_user_controls` | Extracted control enabling, disabling, and resetting into `_configure_user_controls`, leaving `_refresh_user_controls` responsible for coordinating the refresh | Long Method / Multiple Responsibilities | 345 passed, 3 skipped, 1 xfailed |
| Extract Method (Recommendations GUI) | `src/ui/movie_card.py`, `MovieCard.__init__` | Poster path resolution, image loading, scaling and the missing-poster fallback were inline in `__init__` â†’ moved unchanged into `_load_poster()` | Long Method / Multiple Responsibilities | 346 passed, 3 skipped, 1 xfailed; focused catalog tests: 13 passed |
| Extract Method (#24) | `src/ui/movie_detail_window.py`, `_build_widgets` | Similar-movie widget initialization was inline → extracted into `_build_similar_widgets()` | Mixed Responsibilities | 17 focused tests passed |
| Extract Method (FR-04) | `src/ui/movie_detail_window.py`, `_build_widgets()` | Replaced the module-level `RATING_CHOICES` list with `_generate_rating_choices()`, separating rating generation from GUI initialization while preserving the half-star scale | Module-level mutable state / Mixed Responsibilities | 17 focused tests passed |
| Extract Method (#24) | `src/ui/movie_detail_window.py`, `_build_layout()` | Extracted the creation of the More Like This layout section into `_build_similar_layout()` | Mixed Responsibilities | Focused tests passed |

## Issue #33 - Refactoring of Pablo's earlier issues (#2, #6, #9, #12, #15, #22, #23, #24, #30)

| Name | Location | Before → after | Smell | Tests passed |
|---|---|---|---|---|
| Remove Dead Code (#33, code from #9) | `src/database/movie_repository.py`, `MovieRepository.search_by_title`, `MovieRepository.get_movies_by_genre` | Two query methods with no callers in `src/`, `tests/` or `scripts/` (replaced by `search_movies` in #6) → removed (36 lines). Their title `LIKE` and genre `EXISTS` filters still live in `search_movies` | Dead Code (also duplicated the filters in `search_movies`) | Yes: 362 passed, 1 xfailed (same as before the change) |
| Extract Method (#33, code from #6 and #9) | `src/database/movie_repository.py`: `get_popular_movies`, `search_movies`; `src/database/watchlist_repository.py`: `get_watchlist` | Each method opened a transaction, ran `fetchall()` and mapped the rows with `[row_to_movie(row) for row in rows]` → one module-level `fetch_movies(database, query, params)` next to `row_to_movie`; the three methods now only build their SQL and call it. `get_movie` keeps its own `fetchone()` (single movie or `None`). `get_popular_movies_by_genres` (#13, teammate) was left unchanged | Duplicated Code | Yes: 362 passed, 1 xfailed |
| Remove redundant comments (#33, code from #6 and #9) | `src/database/movie_repository.py`: `get_popular_movies`, `search_movies`, `save_movie`; `src/database/watchlist_repository.py`: module header, `add_to_watchlist` | Comments that only restated the file name, the method name or the SQL next to them ("# watchlist_repository python script", "# Function added for issue #6", "Most rated movies" on `get_popular_movies`, "Same order...", "Add the genre if it's new...", "DO NOTHING skips the insert...") and whitespace-only lines → removed. Comments that explain *why* (ON CONFLICT vs REPLACE, LIKE escaping, rowid tie-break, placeholders) were kept | Comments explaining what the code does | Yes: 362 passed, 1 xfailed |
| Extract Superclass / Pull Up Constructor Body (#33, code from #9) | New `src/database/base_repository.py` (`BaseRepository`); `MovieRepository`, `RatingRepository`, `WatchlistRepository` | The same `__init__` (`self.db_path = Path(db_path)`, `self.database = Database(self.db_path)`) and its three imports were copied in each repository → one `BaseRepository.__init__` that the three classes inherit; same default path, same public `db_path` and `database` attributes. `UserRepository` and `FavoriteGenreRepository` (constructors originally written by a teammate) were left unchanged | Duplicated Code | Yes: 362 passed, 1 xfailed |