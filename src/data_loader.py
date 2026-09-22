import csv
import re
from pathlib import Path

ARTICLES = {"The", "A", "An"}

YEAR_RE = re.compile(r"^(.*)\s\((\d{4})\)\s*$")
ALT_TITLE_RE = re.compile(r"^(.*)\s(\([^()]*\))$")


def _parse_title(title: str) -> tuple[str, int | None, bool]:
    title = title.strip()

    year_match = YEAR_RE.match(title)
    if year_match:
        remaining, year = year_match.group(1), int(year_match.group(2))
    else:
        remaining, year = title, None

    alt_match = ALT_TITLE_RE.match(remaining)
    if alt_match:
        main, alt_title = alt_match.group(1), alt_match.group(2)
    else:
        main, alt_title = remaining, None

    inverted = False
    last_comma = main.rfind(",")
    if last_comma != -1:
        suffix = main[last_comma + 1:].strip()
        if suffix in ARTICLES:
            base = main[:last_comma].rstrip()
            main = f"{suffix} {base}"
            inverted = True

    if alt_title:
        main = f"{main} {alt_title}"

    return main, year, inverted


def parse_movie_title(title: str) -> tuple[str, int | None]:
    parsed_title, year, _ = _parse_title(title)
    return parsed_title, year


def load_movies(csv_path: str | Path) -> list[dict]:
    rows = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            parsed_title, year = parse_movie_title(row["title"])
            rows.append(
                {
                    "movieId": row["movieId"],
                    "title": parsed_title,
                    "year": year,
                    "genres": row["genres"],
                }
            )
    return rows


if __name__ == "__main__":
    csv_path = Path("data/ml-32m/movies.csv")

    with open(csv_path, newline="", encoding="utf-8") as f:
        input_row_count = sum(1 for _ in csv.DictReader(f))

    inverted_count = 0
    unchanged_count = 0
    no_year_count = 0

    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        output_row_count = 0
        for row in reader:
            output_row_count += 1
            _, year, inverted = _parse_title(row["title"])
            if inverted:
                inverted_count += 1
            else:
                unchanged_count += 1
            if year is None:
                no_year_count += 1

    assert output_row_count == input_row_count, (
        f"row count mismatch: input={input_row_count} output={output_row_count}"
    )

    print(f"Rows processed: {output_row_count}")
    print(f"Titles inverted (article moved to front): {inverted_count}")
    print(f"Titles left as-is: {unchanged_count}")
    print(f"Titles with year=None: {no_year_count}")
