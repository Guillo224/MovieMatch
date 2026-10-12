from src.tmdb_enrichment import parse_tmdb_response


def test_empty_overview_becomes_none():
    data = {"overview": "", "poster_path": "/poster.jpg", "credits": {"cast": []}}

    result = parse_tmdb_response(data)

    assert result["synopsis"] is None


def test_overview_is_kept_when_present():
    data = {"overview": "A thrilling heist.", "poster_path": None, "credits": {"cast": []}}

    result = parse_tmdb_response(data)

    assert result["synopsis"] == "A thrilling heist."


def test_cast_limited_to_five_and_sorted_by_order():
    cast = [
        {"name": "Sixth", "order": 5},
        {"name": "First", "order": 0},
        {"name": "Third", "order": 2},
        {"name": "Second", "order": 1},
        {"name": "Fifth", "order": 4},
        {"name": "Fourth", "order": 3},
    ]
    data = {"overview": "x", "poster_path": None, "credits": {"cast": cast}}

    result = parse_tmdb_response(data)

    assert result["cast_names"] == ["First", "Second", "Third", "Fourth", "Fifth"]


def test_missing_poster_becomes_none():
    data = {"overview": "x", "poster_path": None, "credits": {"cast": []}}

    result = parse_tmdb_response(data)

    assert result["poster_path"] is None


def test_missing_credits_key_returns_empty_cast():
    data = {"overview": "x", "poster_path": "/p.jpg"}

    result = parse_tmdb_response(data)

    assert result["cast_names"] == []
    assert result["poster_path"] == "/p.jpg"
