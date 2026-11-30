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

## Issue #33 - Refactoring of Pablo's earlier issues (#2, #6, #9, #12, #15, #22, #23, #24, #30)

| Name | Location | Before → after | Smell | Tests passed |
|---|---|---|---|---|
| Remove Dead Code (#33, code from #9) | `src/database/movie_repository.py`, `MovieRepository.search_by_title`, `MovieRepository.get_movies_by_genre` | Two query methods with no callers in `src/`, `tests/` or `scripts/` (replaced by `search_movies` in #6) → removed (36 lines). Their title `LIKE` and genre `EXISTS` filters still live in `search_movies` | Dead Code (also duplicated the filters in `search_movies`) | Yes: 362 passed, 1 xfailed (same as before the change) |
| Extract Method (#33, code from #6 and #9) | `src/database/movie_repository.py`: `get_popular_movies`, `search_movies`; `src/database/watchlist_repository.py`: `get_watchlist` | Each method opened a transaction, ran `fetchall()` and mapped the rows with `[row_to_movie(row) for row in rows]` → one module-level `fetch_movies(database, query, params)` next to `row_to_movie`; the three methods now only build their SQL and call it. `get_movie` keeps its own `fetchone()` (single movie or `None`). `get_popular_movies_by_genres` (#13, teammate) was left unchanged | Duplicated Code | Yes: 362 passed, 1 xfailed |
| Remove redundant comments (#33, code from #6 and #9) | `src/database/movie_repository.py`: `get_popular_movies`, `search_movies`, `save_movie`; `src/database/watchlist_repository.py`: module header, `add_to_watchlist` | Comments that only restated the file name, the method name or the SQL next to them ("# watchlist_repository python script", "# Function added for issue #6", "Most rated movies" on `get_popular_movies`, "Same order...", "Add the genre if it's new...", "DO NOTHING skips the insert...") and whitespace-only lines → removed. Comments that explain *why* (ON CONFLICT vs REPLACE, LIKE escaping, rowid tie-break, placeholders) were kept | Comments explaining what the code does | Yes: 362 passed, 1 xfailed |
| Extract Superclass / Pull Up Constructor Body (#33, code from #9) | New `src/database/base_repository.py` (`BaseRepository`); `MovieRepository`, `RatingRepository`, `WatchlistRepository` | The same `__init__` (`self.db_path = Path(db_path)`, `self.database = Database(self.db_path)`) and its three imports were copied in each repository → one `BaseRepository.__init__` that the three classes inherit; same default path, same public `db_path` and `database` attributes. `UserRepository` and `FavoriteGenreRepository` (constructors originally written by a teammate) were left unchanged | Duplicated Code | Yes: 362 passed, 1 xfailed |
| Extract Constant (#33, code from #9) | `src/database/rating_repository.py`: `get_rating`, `get_user_ratings` | Both queries repeated `SELECT user_id, movie_id, rating, rated_at FROM ratings` → one module-level `RATING_SELECT` next to `_row_to_rating` (same style as `MOVIE_SELECT`); each method only adds its own `WHERE` / `ORDER BY` | Duplicated Code | Yes: 362 passed, 1 xfailed |
| Make value object immutable (#33, code from #9) | `src/models/rating.py`, `Rating` | `@dataclass` → `@dataclass(frozen=True)`. A `Rating` is a value read back from the database and no code or test changes one after creating it (checked with grep), so assigning to a field now raises `FrozenInstanceError` instead of silently changing a copy that is out of sync with the database. Construction and `==` are unchanged | Mutable Objects | Yes: 362 passed, 1 xfailed |
| Remove redundant comments (#33, code from #2, #9, #12, #22 and #30) | `src/database/errors.py` (exception classes); `src/models/rating.py` and `src/models/movie.py` (module headers); `src/services/catalog_service.py` (header, `search`); `db/schema.sql` (users index); `src/database/user_repository.py`, `get_user_by_username` | File-name headers ("# errors.py python script", "# movies.py python script"), a `rating.py` header that described repository features the model does not have, comments above each exception class that repeated its docstring and the module docstring, issue-history notes ("#Done for issue #12", "*changes done ... (issue #22)", "New changes to schema for issue #30", "# Added change for issue #30") and whitespace-only lines → removed; the two 116-127 character #30 comments in `user_repository.py` → one short comment. Comments that explain *why* (field meanings, dependency injection, `PAGE_SIZE` lookup, NOCASE index, `translate_error` branches) were kept. Teammate lines (e.g. `cast_names` in `movie.py`) untouched | Comments explaining what the code does / outdated comments | Yes: 362 passed, 1 xfailed |

## Issue #35 - Favorite genres in the recommendation engine (FR-08)
| Name | Location | Before → after | Smell | Tests passed |
|---|---|---|---|---|
| Extract Method (#35) | `src/services/recommendation_service.py`, `recommend_from_ratings` | Profile building, `cosine_scores`, `top_n` and `_to_recommendations` all inline → `_rank(profile, n, exclude_ids)` holds the scoring and ranking; `recommend_from_ratings` only builds the rating profile and calls it. Done before the functional change, so the favorite-genre and blended profiles reuse `_rank` instead of copying the same three lines | Duplicated code (would have been) | Yes: 362 passed, 1 xfailed (same as before the change) |

## Phase 2 - Keyboard Navigation
| Name | Location | Before → after | Smell | Tests passed |
|---|---|---|---|---|
| Extract Superclass (Keyboard Navigation) | `src/ui/movie_card.py`, `src/ui/styled_widget.py` | Moved generic `paintEvent()` implementation from MovieCard into a reusable StyledWidget superclass while preserving rendering and selection behavior | Potential Duplicated Code | Full regression suite passed before and after refactoring |
| Reuse Extracted Function (Keyboard Navigation) | `src/ui/catalog_window.py`, `clear_results()`; `src/ui/layout_utils.py` | Replaced duplicated layout-clearing loop with the existing `clear_layout()` utility while preserving navigator cleanup | Duplicated Code | 521 passed |
| Reuse Extracted Function (Keyboard Navigation) | `src/ui/catalog_window.py`, `search_movies()`; `src/ui/movie_card_utils.py` | Replaced repeated movie card construction and signal connections with `create_movie_card()` while preserving navigator registration | Duplicated Code | 521 passed |
| Extract Function (Keyboard Navigation) | `tests/conftest.py`, `tests/test_movie_card.py`, `tests/test_movie_list_navigator.py` | Consolidated duplicated movie object construction into a shared `make_movie` factory fixture to ensure consistent test attributes | Duplicated Code | 521 passed |
| Remove Dead Code (Keyboard Navigation) | `tests/test_catalog_window.py` | Removed unused `Path` and `QPoint` imports and redundant local imports of `Qt`, `Movie`, and `MovieCard` | Dead Code / Redundant Code | 521 passed |


## Phase 2 Functional Keyboard Implementation
The following rows describe feature work, not behavior-preserving refactorings.

| Step | Location | Functional change | Verification |
|---|---|---|---|
| 2.4-2.6 | `src/ui/recommendations_window.py`, `src/ui/account_window.py`, `src/ui/watchlist_window.py`, `src/ui/movie_detail_window.py`, `src/ui/movie_list_navigator.py` | Added card navigation to refreshed recommendations, account preview, full watchlist, and similar-movie carousel; carousel uses horizontal arrows while list views remain vertical | 537 passed, 3 skipped, 1 xfailed |
| 2.4, 2.6-2.8 | `src/ui/movie_detail_window.py`, `src/ui/account_window.py`, `src/ui/watchlist_window.py`, `src/ui/recommendations_window.py`, `src/ui/onboarding_window.py`, `src/ui/movie_rating_onboarding_window.py` | Added keyboard actions, Escape/back handling, initial focus, screen focus order, accessible labels/descriptions, and disabled-state checks while retaining existing signals | 537 passed, 3 skipped, 1 xfailed |


## Service Exception Boundary Refactoring
| Name | Location | Before → after | Smell | Tests passed |
|---|---|---|---|---|
| Extract Context Manager | `src/services/error_handling.py`; `catalog_service.py`, `rating_service.py`, `watchlist_service.py` | Replaced 12 duplicated repository exception handlers with `translate_database_errors()`, supporting specialized exception mappings while preserving messages, exception causes, repository interactions, and return values | Duplicated Code | 641 passed, 3 skipped, 1 xfailed; includes four new utility test cases |


## Phase 3 - GUI Redesign
The GUI redesign introduced structural improvements to reduce
duplication, separate presentation responsibilities, and improve
maintainability.

The following changes were completed alongside the GUI redesign.
Verification results correspond to the completed redesign rather
than independently recorded full-suite runs for every extraction.

| Name | Location | Before → after | Smell | Tests passed |
|---|---|---|---|---|
| Extract Class | `src/ui/auth_brand_panel.py`, `AuthBrandPanel`; `LoginWindow`, `RegisterWindow` | Authentication branding and layout responsibilities → shared branding component used by both authentication windows | Duplicated Code / Mixed Responsibilities | Final regression: 667 passed |
| Extract Method | `src/ui/movie_card.py`, `MovieCard` | Card construction responsibilities → separate `_build_list_layout()` and `_build_poster_layout()` methods with shared selection and poster-loading behavior | Long Method / Mixed Responsibilities | Final regression: 667 passed |
| Extract Method | `src/ui/account_window.py`, `AccountWindow` | Account interface construction → dedicated methods for the header, profile, statistics, watchlist preview, and account settings | Long Method / Multiple Responsibilities | Final regression: 667 passed |
| Extract Method | `src/ui/recommendations_window.py`, `RecommendationsWindow` | Recommendation presentation updates → dedicated `_reset_presentation()` and `_update_presentation()` methods | Mixed Responsibilities | Final regression: 667 passed |
| Extract Function | `src/ui/window_utils.py`, `switch_window()` | Authentication window transition responsibilities → reusable function for window geometry, visibility, and window-state management | Mixed Responsibilities | Final regression: 667 passed |
| Centralize Styling / Extract Constant | `src/ui/theme.py`, `apply_theme()` | Distributed presentation settings → centralized stylesheet, palette, typography, colors, and control dimensions | Scattered Styling / Magic Values | Final regression: 667 passed |
| Remove Dead Code | `tests/test_movie_card.py` | Unused local movie factory → existing shared `make_movie` fixture | Dead Code | Final regression: 667 passed |
| Parameterize Tests | `tests/test_movie_card.py` | Tests restricted to the default card presentation → shared parameterized tests for list and poster presentations | Potential Duplicated Test Code | Final regression: 667 passed |

## Phase 3 - Functional GUI Implementation
The following changes represent functional or visual improvements,
rather than strictly behavior-preserving refactorings.

| Location | Functional change | Verification |
|---|---|---|
| `src/ui/login_window.py`, `src/ui/register_window.py` | Redesigned authentication interfaces with shared branding, persistent field labels, and improved window transitions | Full regression passed |
| `src/ui/catalog_window.py` | Redesigned catalog header, search controls, genre filtering, results, and pagination | Full regression passed |
| `src/ui/movie_detail_window.py` | Improved movie metadata presentation, poster display, rating controls, watchlist actions, and similar-movie navigation | Full regression passed |
| `src/ui/recommendations_window.py` | Redesigned recommendation interface with distinct personalized and popular recommendation presentations | Full regression passed |
| `src/ui/onboarding_window.py`, `src/ui/movie_rating_onboarding_window.py` | Redesigned genre selection and rating onboarding, including progress indicators and keyboard navigation | Full regression passed |
| `src/ui/movie_card.py`, `src/ui/movie_card_utils.py` | Added poster presentation while retaining list presentation as the default | Full regression passed |
| `src/ui/account_window.py` | Added personal dashboard, saved-movie statistics, horizontal poster collection, and collapsible account settings | Full regression passed |
| `src/ui/watchlist_window.py` | Redesigned the full watchlist interface while preserving movie selection and navigation | Full regression passed |
| `src/ui/account_window.py` | Clears sensitive password input when leaving or collapsing account settings | Full regression passed |
| `tests/test_movie_card.py`, `tests/test_account_window.py` | Expanded coverage for poster rendering, image fallback, keyboard navigation, account statistics, and settings behavior | 173 targeted tests passed |

### Phase 3 Verification Summary
- Pre-redesign baseline: 637 passing tests.
- Final targeted GUI regression: 173 passing tests.
- Final full regression: 667 passing tests.
- Net increase: 30 passing test cases.
- Git whitespace validation: passed.

No database schema changes or additional external dependencies
were introduced by the GUI redesign.

## Final Integration Verification
The GUI redesign, service exception boundary refactoring,
and submission package improvements were successfully integrated.

- Full integrated regression: 672 passing tests.
- Net increase from the pre-redesign baseline: 35 passing tests.
- README and refactoring log conflicts successfully resolved.
- Architecture documentation reconciled.
- Git whitespace validation: passed.

No unexpected test failures were reported during final integration.

## Issue #38 - Password rules at registration

| Name | Location | Before → after | Smell | Tests passed |
|---|---|---|---|---|
| Replace Magic Number with Constant (#38) | `src/services/auth_service.py`: `_verify_password`, `_validate_password`; `src/ui/register_window.py` | Literal `8` and `72` in the service and the rules repeated in the Register hint → module-level `MIN_PASSWORD_LENGTH`, `MAX_PASSWORD_BYTES`, `PASSWORD_SYMBOLS`; the hint reads them, so the service is the single source of the rules | Magic numbers / Duplicated knowledge | Yes: 707 passed, 1 xfailed |
| Extract Function (#38) | `src/services/auth_service.py`, `_password_rule_failures()` | Sequential `if`/`raise` checks that stopped at the first failure → one function that evaluates a table of (rule met, description) rows and returns every failure; `_validate_password` only raises | Long method in the making / Logic not expressible as a decision table | Yes: 707 passed, 1 xfailed |
| Remove Dead Code (#38) | `src/main.py`, `save_favorite_genres`; `src/ui/account_window.py`, `refresh_watchlist_preview`; `src/ui/watchlist_window.py`, `refresh_watchlist` | Debug `print` calls and the now-unused `error` variable removed; users still see "Unable to load your watchlist." | Dead code / Debug output | Yes: 707 passed, 1 xfailed |

## Issue #39 - Onboarding navigation and excluded genres in the GUI

| Name | Location | Before → after | Smell | Tests passed |
|---|---|---|---|---|
| Extract Function (#39) | `src/main.py`, `show_genre_onboarding()` | The code that checks the saved genres and shows genre selection lived inside `show_home` → its own function, reused by login, **Back to Genres** and **Complete Onboarding** | Duplicated code (would have been copied three times) | Yes: 734 passed, 1 xfailed |
| Extract Function / Decision table (#39) | `src/services/onboarding_service.py`, `pending_onboarding_step()` | Deciding which onboarding step is pending would have lived in `main.py`, which has no tests → a pure function documented as a decision table (complete → none; no genres → genres; genres → ratings) and tested for every row | Logic not testable / not expressible as a table | Yes: 734 passed, 1 xfailed |
| Replace Magic Number with Constant (#39) | `src/main.py`, `show_rating_onboarding`; `src/services/onboarding_service.py` | Literal `limit=20` → `OnboardingService.SUGGESTED_MOVIES = 40`, next to `REQUIRED_RATINGS` | Magic number | Yes: 734 passed, 1 xfailed |
| Remove Duplicated Code (#39) | `src/ui/onboarding_window.py`, `__init__` | The window filtered `"(no genres listed)"` on its own, a partial copy of `EXCLUDED_GENRES` that missed IMAX → `CatalogService.get_genres()` filters with `visible_genres()`, which reuses `EXCLUDED_GENRES`; the window only drops empty names | Duplicated knowledge | Yes: 734 passed, 1 xfailed |
| Extract Method (#39) | `src/ui/movie_rating_onboarding_window.py`, `set_progress()`; `src/main.py` | The same `"Movies rated: {min(count, 5)} / 5"` text was built in four handlers of `main.py`, with the literal `5` → one window method that takes the count and `OnboardingService.REQUIRED_RATINGS`, and also says "You can finish now or keep rating." once five movies are rated | Duplicated code / Magic number | Yes: 734 passed, 1 xfailed |

## Final Code Quality and Refactoring Audit

A final static analysis audit was conducted using Ruff to identify remaining code smells, unnecessary dependencies, redundant operations, and inconsistencies in the source code and automated tests. The initial audit identified 80 lint violations.

| Name | Location | Before → After | Code Smell | Test Verification |
|---|---|---|---|---|
| Remove Dead Code | `tests/test_movie_card.py` | Removed the obsolete local `make_movie()` factory in favor of the shared fixture from `conftest.py`. | Dead Code, Duplicated Code | 43 targeted tests passed. |
| Remove Unused Imports | Source and test modules | Removed three initially unused imports and two additional imports made redundant by UTC syntax modernization. | Unnecessary Dependencies, Dead Code | 104 targeted tests passed for the initial removal; subsequent regression verification performed. |
| Simplify Iteration Logic | Account and onboarding windows; login and registration navigation tests | Replaced six adjacent-element `zip()` operations with `itertools.pairwise()`, eliminating unnecessary sequence slicing. | Unnecessary Complexity | 120 targeted tests passed. |
| Rename Variable | `tests/test_movie_detail_window.py` | Added underscore prefixes to four intentionally unused unpacked variables. | Unclear Intent | Movie detail regression tests passed. |
| Organize Imports | Source and test modules | Standardized import ordering and grouping throughout the project. | Inconsistent Code Organization |Final regression: 734 passed, 3 skipped, 1 xfailed. |
| Simplify Expression | `src/tmdb_enrichment.py`, `src/validation/packaging.py` | Replaced legacy UTC timezone references with `datetime.UTC` and removed redundant imports. | Redundant Syntax | Targeted regression tests passed. |
| Remove Redundant Arguments | Affected source and test modules | Removed explicit UTF-8 encoding arguments where Python already uses UTF-8 by default. | Redundant Code | Final full-suite verification pending. |
| Simplify Context Managers | `tests/test_service_error_handling.py` | Combined three nested context managers while preserving their execution order and exception-handling behavior. | Unnecessary Nesting | Targeted regression tests passed. |
| Make Default Behavior Explicit | `tests/test_persistence_restart.py`, `tests/test_rating_recommendation_flow.py` | Explicitly specified `check=False` in subprocess calls, preserving the existing default behavior. | Implicit Configuration | Persistence and recommendation regression tests passed. |
| Stabilize GUI Test | `tests/test_recommendations_window.py` | Added explicit window activation and condition-based waits for keyboard focus acquisition and transfer. Preserved all original behavioral expectations. | Timing-dependent Test | Six consecutive isolated executions and full regression passed. |
### Exception-Handling Improvements

The following corrections were performed alongside the behavior-preserving refactorings.

| Location | Improvement | Verification |
|---|---|---|
| Account, catalog, and watchlist windows | Replaced broad exception handlers with specific service-layer exceptions and applicable validation exceptions. | Targeted regression tests passed. |
| `tests/test_account_window.py` | Updated the simulated service failure to use `ServiceError` and added three parameterized cases verifying that unexpected exceptions propagate during direct method calls. | Three additional regression cases passed. |
| Movie detail and recommendation workers | Retained broad exception handlers at worker-thread boundaries to forward unexpected failures to the GUI. Documented these intentional exceptions using localized Ruff suppressions. | Worker regression tests passed. |
| `src/services/recommendation_service.py` | Preserved the established `ValueError` contract for invalid movie identifiers through a documented, localized Ruff suppression. | Existing exception contract retained. |

These changes improve maintainability, readability, and consistency while preserving established application contracts wherever possible. Exception-handling corrections intentionally distinguish expected service failures from unexpected programming errors.

### Final Verification

The final code quality audit was completed successfully on November 29, 2026.

| Metric | Initial Baseline | Final Result |
|---|---:|---:|
| Passing tests | 731 | 734 |
| Unexpected test failures | 0 | 0 |
| Skipped tests | 3 | 3 |
| Expected failures | 1 | 1 |
| Reported Ruff violations | 80 | 0 |

The final regression suite completed in 80.03 seconds, with no unexpected failures. Git whitespace validation also passed.

Three dataset-dependent tests were skipped because a populated movie database was unavailable at the expected location in the testing environment. One expected failure remains documented for repository-level half-star rating validation, which is enforced at the service layer.

Three localized Ruff suppressions were intentionally retained to preserve established exception contracts and worker-thread error handling.

The final audit improved code maintainability, consistency, exception handling, and automated test reliability without introducing new application features.

### Usability Corrections

| Location | Improvement | Verification |
|---|---|---|
| `src/ui/register_window.py`, `tests/test_register_navigation.py` | Displayed the existing 72-byte password limit and updated the corresponding GUI test. | 79 targeted tests passed; full regression passed. |