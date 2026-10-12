"""
tmdb_enrichment.py - Fetch synopsis, top cast and poster from TMDB (issue #5).

Offline, resumable enrichment script. Run from the project root:

    python -m src.tmdb_enrichment --limit 20

TMDB is called only here, never by the app at runtime (FR-07, FR-09).
"""

import argparse
import csv
import math
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

from db.db_init import DEFAULT_DB_PATH, get_connection
from src.data_loader import RATING_COUNT_THRESHOLD

TMDB_API_BASE = "https://api.themoviedb.org/3"
TMDB_IMAGE_BASE = "https://image.tmdb.org/t/p/w185"

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
POSTERS_DIR = Path("assets/posters")
REPORT_DIR = Path("data/reports")
PROGRESS_PATH = REPORT_DIR / "tmdb_enrichment_progress.csv"
REPORT_PATH = REPORT_DIR / "tmdb_enrichment_report.txt"

MAX_RETRIES = 3
REQUEST_TIMEOUT = 10
REQUESTS_PER_SECOND = 20
BATCH_SIZE = 200
MAX_CAST = 5

PROGRESS_FIELDS = ["movie_id", "tmdb_id", "status", "timestamp"]


class TmdbNotFound(Exception):
    pass


class TmdbRequestFailed(Exception):
    pass


class Throttle:
    """Caps outgoing requests to roughly `rate_per_sec` per second."""

    def __init__(self, rate_per_sec: float):
        self.min_interval = 1.0 / rate_per_sec
        self._last_call = 0.0

    def wait(self) -> None:
        now = time.monotonic()
        elapsed = now - self._last_call
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)
        self._last_call = time.monotonic()


def parse_env_file(path: Path) -> dict:
    """Minimal KEY=VALUE .env parser (no python-dotenv dependency)."""
    values = {}
    if not path.exists():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def load_tmdb_token() -> str:
    import os

    token = os.environ.get("TMDB_READ_TOKEN")
    if not token:
        token = parse_env_file(ENV_PATH).get("TMDB_READ_TOKEN")
    if not token:
        raise RuntimeError(
            "TMDB_READ_TOKEN is not set. Set it as an environment variable or "
            f"add it to {ENV_PATH} (TMDB_READ_TOKEN=<token>)."
        )
    return token


def parse_tmdb_response(data: dict) -> dict:
    """Pure parsing of one TMDB /movie/{id}?append_to_response=credits payload."""
    overview = data.get("overview") or None

    cast = data.get("credits", {}).get("cast") or []
    cast_sorted = sorted(cast, key=lambda c: c.get("order", math.inf))
    cast_names = [c["name"] for c in cast_sorted[:MAX_CAST]]

    poster_path = data.get("poster_path") or None

    return {"synopsis": overview, "cast_names": cast_names, "poster_path": poster_path}


def get_eligible_movies(conn, threshold: int = RATING_COUNT_THRESHOLD) -> list[tuple[int, int]]:
    rows = conn.execute(
        "SELECT movie_id, tmdb_id FROM movies WHERE tmdb_id IS NOT NULL AND rating_count >= ?",
        (threshold,),
    ).fetchall()
    return [(int(movie_id), int(tmdb_id)) for movie_id, tmdb_id in rows]


def load_progress(path: Path = PROGRESS_PATH) -> dict:
    """movie_id -> latest recorded status. Later rows (retries) win."""
    progress = {}
    if not path.exists():
        return progress
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            progress[int(row["movie_id"])] = row["status"]
    return progress


def append_progress(rows: list[tuple], path: Path = PROGRESS_PATH) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    is_new = not path.exists()
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if is_new:
            writer.writerow(PROGRESS_FIELDS)
        writer.writerows(rows)


def fetch_movie_json(session: requests.Session, tmdb_id: int, headers: dict, throttle: Throttle) -> dict:
    url = f"{TMDB_API_BASE}/movie/{tmdb_id}"
    params = {"append_to_response": "credits", "language": "en-US"}

    attempt = 0
    while True:
        throttle.wait()
        try:
            response = session.get(url, headers=headers, params=params, timeout=REQUEST_TIMEOUT)
        except (requests.ConnectionError, requests.Timeout) as exc:
            attempt += 1
            if attempt > MAX_RETRIES:
                raise TmdbRequestFailed(str(exc)) from exc
            time.sleep(2**attempt)
            continue

        if response.status_code == 200:
            return response.json()
        if response.status_code == 404:
            raise TmdbNotFound()
        if response.status_code == 429:
            retry_after = response.headers.get("Retry-After")
            wait_seconds = float(retry_after) if retry_after else 2 ** min(attempt + 1, 6)
            attempt += 1
            time.sleep(wait_seconds)
            continue
        if 500 <= response.status_code < 600:
            attempt += 1
            if attempt > MAX_RETRIES:
                raise TmdbRequestFailed(f"HTTP {response.status_code}")
            time.sleep(2**attempt)
            continue

        raise TmdbRequestFailed(f"HTTP {response.status_code}")


def download_poster(
    session: requests.Session, poster_path: str, movie_id: int, throttle: Throttle
) -> str | None:
    dest = POSTERS_DIR / f"{movie_id}.jpg"
    if dest.exists():
        return dest.as_posix()

    url = f"{TMDB_IMAGE_BASE}{poster_path}"
    attempt = 0
    while True:
        throttle.wait()
        try:
            response = session.get(url, timeout=REQUEST_TIMEOUT)
        except (requests.ConnectionError, requests.Timeout):
            attempt += 1
            if attempt > MAX_RETRIES:
                return None
            time.sleep(2**attempt)
            continue

        if response.status_code == 200:
            POSTERS_DIR.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(response.content)
            return dest.as_posix()
        if 500 <= response.status_code < 600:
            attempt += 1
            if attempt > MAX_RETRIES:
                return None
            time.sleep(2**attempt)
            continue

        return None


def process_movie(
    session: requests.Session,
    headers: dict,
    throttle: Throttle,
    cache: dict,
    movie_id: int,
    tmdb_id: int,
) -> tuple:
    """Returns (status, synopsis, cast_names, poster_rel_path, poster_missing_on_tmdb)."""
    if tmdb_id not in cache:
        try:
            data = fetch_movie_json(session, tmdb_id, headers, throttle)
            cache[tmdb_id] = {"status": "ok", **parse_tmdb_response(data)}
        except TmdbNotFound:
            cache[tmdb_id] = {"status": "not_found", "synopsis": None, "cast_names": [], "poster_path": None}
        except TmdbRequestFailed:
            cache[tmdb_id] = {"status": "failed", "synopsis": None, "cast_names": [], "poster_path": None}

    cached = cache[tmdb_id]
    if cached["status"] != "ok":
        return cached["status"], None, [], None, False

    poster_missing = cached["poster_path"] is None
    poster_rel = None
    if cached["poster_path"]:
        poster_rel = download_poster(session, cached["poster_path"], movie_id, throttle)

    return "ok", cached["synopsis"], cached["cast_names"], poster_rel, poster_missing


def update_movies(conn, rows: list[tuple]) -> None:
    """rows: (synopsis, cast_names_joined, poster_path, movie_id) for status == ok."""
    if not rows:
        return
    conn.executemany(
        "UPDATE movies SET synopsis = ?, cast_names = ?, poster_path = ? WHERE movie_id = ?",
        rows,
    )
    conn.commit()


def write_report(stats: dict, report_path: Path = REPORT_PATH) -> None:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "TMDB Enrichment Report",
        f"Eligible movies (tmdb_id set, rating_count >= {RATING_COUNT_THRESHOLD}): {stats['eligible']}",
        f"Processed this run: {stats['processed']}",
        f"  ok: {stats['ok']}",
        f"  not_found: {stats['not_found']}",
        f"  failed: {stats['failed']}",
        f"With synopsis: {stats['with_synopsis']}",
        f"With cast: {stats['with_cast']}",
        f"With poster: {stats['with_poster']}",
        f"Posters missing on TMDB: {stats['posters_missing']}",
        f"Elapsed time: {stats['elapsed']:.1f}s",
    ]
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def main() -> None:
    parser = argparse.ArgumentParser(description="Enrich movies with TMDB data (issue #5).")
    parser.add_argument("--limit", type=int, default=None, help="Process only the first N pending movies.")
    parser.add_argument("--retry-failed", action="store_true", help="Include movies previously marked failed.")
    args = parser.parse_args()

    token = load_tmdb_token()
    headers = {"Authorization": f"Bearer {token}"}

    conn = get_connection(DEFAULT_DB_PATH)
    try:
        eligible = get_eligible_movies(conn)
        progress = load_progress()

        pending = []
        for movie_id, tmdb_id in eligible:
            status = progress.get(movie_id)
            if status in ("ok", "not_found"):
                continue
            if status == "failed" and not args.retry_failed:
                continue
            pending.append((movie_id, tmdb_id))

        if args.limit is not None:
            pending = pending[: args.limit]

        session = requests.Session()
        throttle = Throttle(REQUESTS_PER_SECOND)
        cache = {}

        counts = {"ok": 0, "not_found": 0, "failed": 0}
        with_synopsis = with_cast = with_poster = posters_missing = 0

        update_batch = []
        progress_batch = []

        start = time.perf_counter()
        for i, (movie_id, tmdb_id) in enumerate(pending, start=1):
            status, synopsis, cast_names, poster_rel, poster_missing = process_movie(
                session, headers, throttle, cache, movie_id, tmdb_id
            )
            counts[status] += 1
            if synopsis:
                with_synopsis += 1
            if cast_names:
                with_cast += 1
            if poster_rel:
                with_poster += 1
            if poster_missing:
                posters_missing += 1

            if status == "ok":
                update_batch.append(
                    (synopsis, "|".join(cast_names) if cast_names else None, poster_rel, movie_id)
                )
            progress_batch.append(
                (movie_id, tmdb_id, status, datetime.now(timezone.utc).isoformat())
            )

            if len(update_batch) >= BATCH_SIZE or len(progress_batch) >= BATCH_SIZE or i == len(pending):
                update_movies(conn, update_batch)
                append_progress(progress_batch)
                update_batch = []
                progress_batch = []

        elapsed = time.perf_counter() - start

        stats = {
            "eligible": len(eligible),
            "processed": len(pending),
            "ok": counts["ok"],
            "not_found": counts["not_found"],
            "failed": counts["failed"],
            "with_synopsis": with_synopsis,
            "with_cast": with_cast,
            "with_poster": with_poster,
            "posters_missing": posters_missing,
            "elapsed": elapsed,
        }
        write_report(stats)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
