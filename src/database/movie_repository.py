"""
movie_repository.py - Movie persistence and query operations (FR-03, issue #9).

Reads the MovieLens catalog loaded by data_loader.py (#8) plus the TMDB
fields from the enrichment issues (#3, #5). Genres come from the
genres / movie_genres tables and are returned as a list on each Movie.
"""

from pathlib import Path

from db.db_init import DEFAULT_DB_PATH
from src.database.connection import Database
from src.models.movie import Movie

# Base query for every movie lookup. The subquery joins all the genres
# of a movie into one text like "Comedy|Drama", so each movie is one row.
# The watchlist repository reuses this too.
MOVIE_SELECT = """
    SELECT m.movie_id, m.tmdb_id, m.title, m.release_year, m.synopsis,
           m.cast_names, m.poster_path, m.avg_rating, m.rating_count,
           (SELECT GROUP_CONCAT(g.name, '|')
              FROM movie_genres mg
              JOIN genres g ON g.genre_id = mg.genre_id
             WHERE mg.movie_id = m.movie_id) AS genres
      FROM movies m
"""


def row_to_movie(row):
    # Split "Comedy|Drama" back into a list. Sorted so the order is always the same.
    genres = sorted(row["genres"].split("|")) if row["genres"] else []
    # cast_names keeps TMDB's billing order, so it is split but not sorted.
    cast_names = row["cast_names"].split("|") if row["cast_names"] else []
    return Movie(
        movie_id=row["movie_id"],
        title=row["title"],
        release_year=row["release_year"],
        tmdb_id=row["tmdb_id"],
        synopsis=row["synopsis"],
        poster_path=row["poster_path"],
        avg_rating=row["avg_rating"],
        rating_count=row["rating_count"],
        genres=genres,
        cast_names=cast_names,
    )


def _escape_like(text):
    # In LIKE, % and _ are wildcards. Escape them so a search for "50%"
    # looks for that exact text instead of matching everything.
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class MovieRepository:
    def __init__(self, db_path=DEFAULT_DB_PATH):
        self.db_path = Path(db_path)
        self.database = Database(self.db_path)

    # ---------- queries ----------

    def get_movie(self, movie_id):
        with self.database.transaction() as connection:
            row = connection.execute(
                MOVIE_SELECT + " WHERE m.movie_id = ?", (movie_id,)
            ).fetchone()

        if row is None:
            return None
        return row_to_movie(row)

    def search_by_title(self, text, limit=50):
        # Case-insensitive search, most rated movies first (FR-03).
        text = text.strip()
        if not text:
            return []

        with self.database.transaction() as connection:
            rows = connection.execute(
                MOVIE_SELECT
                + """
                 WHERE m.title LIKE ? ESCAPE '\\'
                 ORDER BY m.rating_count DESC, m.title
                 LIMIT ?
                """,
                (f"%{_escape_like(text)}%", limit),
            ).fetchall()
        return [row_to_movie(row) for row in rows]

    def get_movies_by_genre(self, genre, limit=50, min_ratings=0):
        with self.database.transaction() as connection:
            rows = connection.execute(
                MOVIE_SELECT
                + """
                 WHERE m.rating_count >= ?
                   AND EXISTS (SELECT 1
                                 FROM movie_genres mg
                                 JOIN genres g ON g.genre_id = mg.genre_id
                                WHERE mg.movie_id = m.movie_id
                                  AND g.name = ? COLLATE NOCASE)
                 ORDER BY m.rating_count DESC, m.title
                 LIMIT ?
                """,
                (min_ratings, genre, limit),
            ).fetchall()
        return [row_to_movie(row) for row in rows]

    def get_popular_movies(self, limit=20, min_ratings=50):
        # Most rated movies, for the onboarding screen (FR-08).
        # min_ratings=50 matches the threshold the team picked for ml-32m.
        with self.database.transaction() as connection:
            rows = connection.execute(
                MOVIE_SELECT
                + """
                 WHERE m.rating_count >= ?
                 ORDER BY m.rating_count DESC, m.title
                 LIMIT ?
                """,
                (min_ratings, limit),
            ).fetchall()
        return [row_to_movie(row) for row in rows]
    

    # FR-08 (Issue #13): Retrieve popular movies for first-time onboarding.
    # Matches ANY of the user's selected favorite genres (OR logic).
    # Uses EXISTS to prevent duplicate movies when multiple genres match.
    # Results are ordered by rating count, highest first.
    def get_popular_movies_by_genres(
        self, genres, limit=20, min_ratings=50
    ):
        """Return popular movies matching at least one selected genre."""

        if not genres:
            return []

        placeholders = ", ".join("?" for _ in genres)

        query = MOVIE_SELECT + f"""
            WHERE m.rating_count >= ?
            AND EXISTS (
                SELECT 1
                FROM movie_genres mg
                JOIN genres g ON g.genre_id = mg.genre_id
                WHERE mg.movie_id = m.movie_id
                    AND g.name COLLATE NOCASE IN ({placeholders})
            )
            ORDER BY m.rating_count DESC, m.title
            LIMIT ?
        """

        params = [min_ratings, *genres, limit]

        with self.database.transaction() as connection:
            rows = connection.execute(query, params).fetchall()

        return [row_to_movie(row) for row in rows]

    # Function added for issue #6
    
    def search_movies(self, title=None, genre=None, limit=50, offset=0):
        # Main query for the Catalog screen (FR-03, issue #6).
        # - No filters: browse the whole catalog one page at a time.
        # - title and/or genre: only movies that match every filter given.
        # Same order as the other queries: most rated first, then by title.
        # The GUI asks for the next page with offset (page 2 = offset 50).
        
        if limit < 1 or offset < 0:
            raise ValueError("limit must be at least 1 and offset can't be negative.")

        conditions = []
        params = []

        # A blank search box means "no title filter", not "no results",
        # so the Catalog screen can show everything before the user types.
        if title and title.strip():
            conditions.append("m.title LIKE ? ESCAPE '\\'")
            params.append(f"%{_escape_like(title.strip())}%")

        if genre:
            conditions.append(
                """EXISTS (SELECT 1
                             FROM movie_genres mg
                             JOIN genres g ON g.genre_id = mg.genre_id
                            WHERE mg.movie_id = m.movie_id
                              AND g.name = ? COLLATE NOCASE)"""
            )
            params.append(genre)

        # Only our own fixed SQL pieces are joined into the query.
        # Whatever the user typed always goes in through ? placeholders.
        query = MOVIE_SELECT
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        query += " ORDER BY m.rating_count DESC, m.title LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        with self.database.transaction() as connection:
            rows = connection.execute(query, params).fetchall()
        return [row_to_movie(row) for row in rows]

    def get_all_genres(self):
        with self.database.transaction() as connection:
            rows = connection.execute("SELECT name FROM genres ORDER BY name").fetchall()
        return [row["name"] for row in rows]

    def count_movies(self):
        with self.database.transaction() as connection:
            return connection.execute("SELECT COUNT(*) FROM movies").fetchone()[0]

    # ---------- persistence ----------

    def save_movie(self, movie):
        # Insert a new movie, or update it if the movie_id already exists.
        # We use ON CONFLICT DO UPDATE instead of INSERT OR REPLACE on purpose:
        # REPLACE deletes the old row first, and ON DELETE CASCADE would then
        # wipe every rating and watchlist entry for that movie.
        with self.database.transaction() as connection:
            connection.execute(
                """
                INSERT INTO movies (movie_id, tmdb_id, title, release_year, synopsis,
                                    cast_names, poster_path, avg_rating, rating_count)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT (movie_id) DO UPDATE SET
                    tmdb_id      = excluded.tmdb_id,
                    title        = excluded.title,
                    release_year = excluded.release_year,
                    synopsis     = excluded.synopsis,
                    cast_names   = excluded.cast_names,
                    poster_path  = excluded.poster_path,
                    avg_rating   = excluded.avg_rating,
                    rating_count = excluded.rating_count
                """,
                (
                    movie.movie_id,
                    movie.tmdb_id,
                    movie.title,
                    movie.release_year,
                    movie.synopsis,
                    "|".join(movie.cast_names) if movie.cast_names else None,
                    movie.poster_path,
                    movie.avg_rating,
                    movie.rating_count,
                ),
            )

            # Replace the movie's genres with the new list.
            connection.execute("DELETE FROM movie_genres WHERE movie_id = ?", (movie.movie_id,))
            for name in movie.genres:
                # Add the genre if it's new, then link it to the movie.
                connection.execute("INSERT OR IGNORE INTO genres (name) VALUES (?)", (name,))
                connection.execute(
                    """
                    INSERT OR IGNORE INTO movie_genres (movie_id, genre_id)
                    SELECT ?, genre_id FROM genres WHERE name = ?
                    """,
                    (movie.movie_id, name),
                )