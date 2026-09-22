-- Pablo's part
-- This is one of the documents for issue #10 of the sep 15-20 schedule
-- sql code for the sqlite schema

-- MovieMatch — SQLite schema (Issue #10, NFR-03)
PRAGMA foreign_keys = ON;  -- SQLite las trae OFF por defecto en cada conexión; sin esto, las FOREIGN KEY de abajo se ignoran silenciosamente.

-- users: cuentas locales (FR-01)
CREATE TABLE IF NOT EXISTS users (
    user_id             INTEGER PRIMARY KEY AUTOINCREMENT,
    username            TEXT    NOT NULL UNIQUE,
    password_hash       TEXT    NOT NULL,
    onboarding_complete INTEGER NOT NULL DEFAULT 0 CHECK (onboarding_complete IN (0, 1)),
    created_at          TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- movies: catálogo MovieLens ml-32m
-- movie_id reutiliza el movieId propio de MovieLens (llave natural) en vez de un id
-- autoincremental, para que la importación (issue #8) y la reconciliación con TMDB
-- (issue #3) no necesiten una tabla de traducción de IDs.
CREATE TABLE IF NOT EXISTS movies (
    movie_id      INTEGER PRIMARY KEY,
    tmdb_id       INTEGER,
    title         TEXT    NOT NULL,
    release_year  INTEGER,
    synopsis      TEXT,
    poster_path   TEXT,
    avg_rating    REAL,          -- promedio comunitario de MovieLens (display/FR-03, onboarding/FR-08) — NO es la calificación personal del usuario
    rating_count  INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_movies_tmdb_id ON movies (tmdb_id);

-- genres / movie_genres: normalizados a partir del string de géneros de MovieLens,
-- porque el motor de recomendación necesita un vector con una dimensión por género.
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

-- ratings: calificación personal del usuario (FR-04) — insumo del motor de recomendación.
-- La llave primaria compuesta (user_id, movie_id) garantiza una sola calificación por
-- usuario por película, sin necesitar un id separado ni chequeo extra en la app.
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

-- watchlist: lista de "quiero ver" del usuario (FR-06) — misma lógica de llave compuesta que ratings.
CREATE TABLE IF NOT EXISTS watchlist (
    user_id  INTEGER NOT NULL,
    movie_id INTEGER NOT NULL,
    added_at TEXT    NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (user_id, movie_id),
    FOREIGN KEY (user_id)  REFERENCES users (user_id)   ON DELETE CASCADE,
    FOREIGN KEY (movie_id) REFERENCES movies (movie_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_watchlist_movie_id ON watchlist (movie_id);