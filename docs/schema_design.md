# MovieMatch — SQLite Schema & Persistence Layer

**Issue:** #2 — Design SQLite schema & persistence layer (NFR-03)
**Requirements supported:** FR-01 (High), FR-04 (High), FR-06 (Medium); directly supports NFR-03 (Reliability)
**Assigned to:** Pablo Rodríguez Ramos
**Related files:** `db/schema.sql`, `db/db_init.py`

## 1. Overview

The persistence layer shall store user accounts, the MovieLens catalog, personal ratings, and watchlists in a single local SQLite database (`moviematch.db`), so that this data persists correctly across application restarts, as required by NFR-03. The schema is defined once in `schema.sql` and applied idempotently by `db_init.py` on every application launch, using `CREATE TABLE IF NOT EXISTS` so existing user data is never overwritten by a restart.

## 2. Entity-relationship summary

users ──1:N── ratings ──N:1── movies ──N:M── genres
│ │
└──────────1:N── watchlist ────┘

- One user can rate many movies; one movie can be rated by many users (`ratings` is the join table, with the personal rating value attached).
- One user can watchlist many movies; one movie can appear on many watchlists (`watchlist` is the join table).
- One movie can belong to many genres, and one genre applies to many movies (`movie_genres` is the join table).

## 3. Table definitions

### 3.1 `users` (supports FR-01 — account management)

| Column | Type | Constraints | Purpose |
|---|---|---|---|
| `user_id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Surrogate key; accounts have no natural external identifier. |
| `username` | TEXT | NOT NULL, UNIQUE | Login identifier. |
| `password_hash` | TEXT | NOT NULL | bcrypt hash, work factor ≥ 12 (NFR-04). The application shall never store a plaintext password. |
| `onboarding_complete` | INTEGER | NOT NULL, DEFAULT 0, CHECK IN (0,1) | Tracks whether the cold-start onboarding flow (FR-08) has run for this account. |
| `created_at` | TEXT | NOT NULL, DEFAULT `datetime('now')` | Audit/debugging field. |

### 3.2 `movies` (supports the MovieLens ml-32m catalog, ~87,585 titles)

| Column | Type | Constraints | Purpose |
|---|---|---|---|
| `movie_id` | INTEGER | PRIMARY KEY | Reuses MovieLens' own `movieId` — see Section 4. |
| `tmdb_id` | INTEGER | nullable | From `links.csv`; nullable because reconciliation (issue #3) may not resolve every title. |
| `title` | TEXT | NOT NULL | |
| `release_year` | INTEGER | nullable | |
| `synopsis` | TEXT | nullable | Populated by the one-time TMDB enrichment (issue #5); never fetched at runtime. |
| `poster_path` | TEXT | nullable | Local asset path, not a live URL — the application is offline-first. |
| `avg_rating` | REAL | nullable | Precomputed MovieLens community average, used for display (FR-03) and onboarding popularity signal (FR-08). This is distinct from a user's personal rating and is never modified by `ratings`. |
| `rating_count` | INTEGER | NOT NULL, DEFAULT 0 | Supporting figure for `avg_rating`. |

### 3.3 `genres` and `movie_genres` (supports the recommendation engine's genre feature vectors)

MovieLens ships genres as a single pipe-delimited string per movie (e.g. `Action|Adventure|Sci-Fi`). That string is normalized into `genres` (one row per distinct genre) and `movie_genres` (a many-to-many join), because the recommendation engine builds one cosine-similarity feature vector per movie with one dimension per genre — a normalized table is what that vector is read from, rather than parsing a delimited string at runtime.

### 3.4 `ratings` (supports FR-04 — personal ratings)

| Column | Type | Constraints | Purpose |
|---|---|---|---|
| `user_id` | INTEGER | part of composite PK, FK → `users` | |
| `movie_id` | INTEGER | part of composite PK, FK → `movies` | |
| `rating` | REAL | NOT NULL, CHECK 0.5–5.0 | Matches the MovieLens half-star scale. |
| `rated_at` | TEXT | NOT NULL, DEFAULT `datetime('now')` | |

The composite primary key `(user_id, movie_id)` guarantees at most one personal rating per user per movie; re-rating a movie is an `UPDATE`/`UPSERT` on the existing row, never a duplicate insert. This table — not `movies.avg_rating` — is the primary input to the recommendation engine, which averages genre feature vectors weighted by these values.

### 3.5 `watchlist` (supports FR-06 — saved "want to watch" list)

| Column | Type | Constraints | Purpose |
|---|---|---|---|
| `user_id` | INTEGER | part of composite PK, FK → `users` | |
| `movie_id` | INTEGER | part of composite PK, FK → `movies` | |
| `added_at` | TEXT | NOT NULL, DEFAULT `datetime('now')` | |

The composite primary key prevents the same movie from appearing twice on one user's watchlist.

## 4. Primary keys

- `users.user_id` and `genres.genre_id` are surrogate keys (`AUTOINCREMENT`), since neither account names nor genre names are guaranteed stable identifiers to build joins on.
- `movies.movie_id` reuses MovieLens' own `movieId` as a natural key rather than inventing a surrogate. MovieLens' `movieId` is already unique across the full ~87,585-title ml-32m dataset and is the join key used by the dataset's own `ratings.csv` and `links.csv` files, so reusing it keeps the import (issue #8) and ID-reconciliation (issue #3) work direct instead of requiring a translation table.
- `ratings` and `watchlist` use composite primary keys `(user_id, movie_id)` rather than a surrogate `id`, because the constraint the application actually needs — one rating/watchlist entry per user per movie — is exactly what a composite key enforces, with no extra uniqueness constraint required.

## 5. Foreign-key relationships

| Child table | Column | References | On delete |
|---|---|---|---|
| `movie_genres` | `movie_id` | `movies.movie_id` | CASCADE |
| `movie_genres` | `genre_id` | `genres.genre_id` | CASCADE |
| `ratings` | `user_id` | `users.user_id` | CASCADE |
| `ratings` | `movie_id` | `movies.movie_id` | CASCADE |
| `watchlist` | `user_id` | `users.user_id` | CASCADE |
| `watchlist` | `movie_id` | `movies.movie_id` | CASCADE |

`ON DELETE CASCADE` is used throughout because a rating or watchlist entry has no meaning once its user or movie no longer exists — for example, deleting an account shall remove that user's ratings and watchlist rather than leaving orphaned rows. SQLite does not enforce foreign keys by default per connection, so `db_init.py` issues `PRAGMA foreign_keys = ON;` on every connection it opens, not only once at setup.

## 6. Required constraints

- `users.username` is `UNIQUE` — two accounts cannot share a login name.
- `users.password_hash` and `movies.title` are `NOT NULL` — an account without a password hash or a catalog entry without a title cannot exist.
- `ratings.rating` is `CHECK (rating >= 0.5 AND rating <= 5.0)` — matches the valid MovieLens rating scale and rejects out-of-range application bugs at the database level, not only in the GUI.
- `users.onboarding_complete` is `CHECK (onboarding_complete IN (0, 1))` — SQLite has no native boolean type, so this constrains the column to the two valid integer values.
- Indexes (`idx_movies_tmdb_id`, `idx_movie_genres_genre_id`, `idx_ratings_movie_id`, `idx_watchlist_movie_id`) are defined on foreign-key columns that are not already covered by a primary key, so that lookups like "all ratings for movie X" or "all genres for movie X" do not require a full table scan across ~87,585 titles.

## 7. Verification against planned application requirements

| Requirement | How the schema supports it |
|---|---|
| FR-01 — account creation/login | `users` table with unique username and hashed password. |
| FR-03 — display community rating | `movies.avg_rating` / `rating_count`, precomputed from MovieLens `ratings.csv`. |
| FR-04 — personal rating | `ratings` table, one row per (user, movie), feeding the recommendation engine. |
| FR-06 — watchlist | `watchlist` table, one row per (user, movie). |
| FR-08 — cold-start onboarding | `users.onboarding_complete` flag; `movies.avg_rating` as the popularity signal shown during onboarding. |
| Recommendation engine (content-based, cosine similarity over genre vectors) | `genres` / `movie_genres` normalized join, plus `ratings` as the per-user weighting input. |
| NFR-03 — reliability across restarts | `CREATE TABLE IF NOT EXISTS` in `schema.sql`, applied by `db_init.py` on every launch without touching existing rows; verified by running `db_init.py` against an existing database and confirming all prior data and table structure are unchanged. |
| NFR-04 — password hashing | `password_hash` column holds only bcrypt output (work factor ≥ 12); no plaintext column exists. |

## 8. Notes for implementation

- All other modules in the persistence layer should obtain connections through `db.db_init.get_connection()` rather than calling `sqlite3.connect()` directly, so the `PRAGMA foreign_keys = ON` guarantee is never skipped.
- `schema.sql` is the single source of truth for table structure; any future schema change (e.g. a new milestone requirement) should be made there and re-verified with `python db_init.py`, not applied ad hoc through the GUI code.