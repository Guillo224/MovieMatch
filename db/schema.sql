-- MovieMatch schema (Issue #2, NFR-03)
PRAGMA foreign_keys = ON;  -- SQLite has this OFF by default per connection; without it, the FOREIGN KEY clauses below are silently ignored.

-- users: local accounts (FR-01)
CREATE TABLE IF NOT EXISTS users (
    user_id             INTEGER PRIMARY KEY AUTOINCREMENT,
    username            TEXT    NOT NULL UNIQUE,
    password_hash       TEXT    NOT NULL,
    password_salt       TEXT    NOT NULL, --per-user salt used by AuthService when hashing (issue #9)
    onboarding_complete INTEGER NOT NULL DEFAULT 0 CHECK (onboarding_complete IN (0, 1)),
    created_at          TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- New changes to schema for issue #30
-- Usernames are unique ignoring upper/lower case, so "pablo" and "Pablo"
-- cannot be two different accounts (issue #30). An index is used instead of
-- changing the column, because CREATE TABLE IF NOT EXISTS never updates a
-- table that already exists, but this index is also added to older databases.
CREATE UNIQUE INDEX IF NOT EXISTS idx_users_username_nocase
    ON users (username COLLATE NOCASE);

-- movies: MovieLens ml-32m catalog
-- movie_id reuses MovieLens' own movieId (natural key) instead of an autoincrement id,
-- so import (issue #8) and TMDB reconciliation (issue #3) never need an ID translation table.
CREATE TABLE IF NOT EXISTS movies (
    movie_id      INTEGER PRIMARY KEY,
    tmdb_id       INTEGER,
    title         TEXT    NOT NULL,
    release_year  INTEGER,
    synopsis      TEXT,
    cast_names    TEXT,          -- up to 5 TMDB cast names, ordered by billing, joined with "|" (issue #5)
    poster_path   TEXT,
    avg_rating    REAL,          -- MovieLens community average (display/FR-03, onboarding/FR-08) — NOT the user's personal rating
    rating_count  INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_movies_tmdb_id ON movies (tmdb_id);

-- genres / movie_genres: normalized from MovieLens' genre string, because the
-- recommendation engine needs one vector dimension per genre.
CREATE TABLE IF NOT EXISTS genres (
    genre_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name     TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS movie_genres (
    movie_id INTEGER NOT NULL,
    genre_id INTEGER NOT NULL,
    PRIMARY KEY (movie_id, genre_id),
    FOREIGN KEY (movie_id) REFERENCES movies (movie_id) ON DELETE CASCADE,
    FOREIGN KEY (genre_id) REFERENCES genres (genre_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_movie_genres_genre_id ON movie_genres (genre_id);

-- ratings: the user's own personal rating (FR-04) — input to the recommendation engine.
-- The composite primary key (user_id, movie_id) guarantees one rating per user per movie,
-- with no separate id column and no extra application-level check needed.
CREATE TABLE IF NOT EXISTS ratings (
    user_id  INTEGER NOT NULL,
    movie_id INTEGER NOT NULL,
    rating   REAL    NOT NULL CHECK (rating >= 0.5 AND rating <= 5.0),
    rated_at TEXT    NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (user_id, movie_id),
    FOREIGN KEY (user_id)  REFERENCES users (user_id)   ON DELETE CASCADE,
    FOREIGN KEY (movie_id) REFERENCES movies (movie_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_ratings_movie_id ON ratings (movie_id);

-- watchlist: the user's "want to watch" list (FR-06) — same composite-key logic as ratings.
CREATE TABLE IF NOT EXISTS watchlist (
    user_id  INTEGER NOT NULL,
    movie_id INTEGER NOT NULL,
    added_at TEXT    NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (user_id, movie_id),
    FOREIGN KEY (user_id)  REFERENCES users (user_id)   ON DELETE CASCADE,
    FOREIGN KEY (movie_id) REFERENCES movies (movie_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_watchlist_movie_id ON watchlist (movie_id);


-- user_favorite_genres: favorite genres selected during onboarding (FR-08).
-- Genre names are stored directly because the MovieLens catalog may
-- reside in a separate database from user accounts.
CREATE TABLE IF NOT EXISTS user_favorite_genres (
    user_id    INTEGER NOT NULL,
    genre_name TEXT NOT NULL,
    PRIMARY KEY (user_id, genre_name),
    FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE CASCADE
);