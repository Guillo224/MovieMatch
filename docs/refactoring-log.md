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
| Extract Function (Final Integration) | `src/ui/account_window.py`, `clear_watchlist_preview()`; `src/ui/watchlist_window.py`, `clear_movies()`; `src/ui/layout_utils.py`, `clear_layout()` | Duplicated layout-clearing loops in both windows → extracted into a shared `clear_layout()` utility while preserving the original methods and widget deletion behavior | Duplicated Code | 396 passed, 3 skipped, 1 xfailed |
| Extract Function (Final Integration) | `src/ui/account_window.py`, `refresh_watchlist_preview()`; `src/ui/watchlist_window.py`, `refresh_watchlist()`; `src/ui/movie_card_utils.py`, `create_movie_card()` | Repeated movie card initialization and selection signal connections → extracted into a shared `create_movie_card()` function while preserving each window's display limits | Duplicated Code | 396 passed, 3 skipped, 1 xfailed |
| Consolidate Duplicate Conditional Fragments (Final Integration) | `src/ui/password_field.py`, `toggle_password_visibility()` | Two conditional branches repeated echo mode, button text, and accessible name updates → consolidated into shared widget operations using conditional values | Duplicated Code | 396 passed, 3 skipped, 1 xfailed |
| Remove Dead Code (Final Integration) | `src/ui/account_window.py`, imports and `__init__()`; `tests/test_login_navigation.py`, imports | Removed unused `QLineEdit`, `pyqtSignal`, and `Qt` imports, redundant button enabling, and an obsolete Watchlist implementation comment | Dead Code / Redundant Code | 396 passed, 3 skipped, 1 xfailed |