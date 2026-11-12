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
