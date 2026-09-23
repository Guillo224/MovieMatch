from src.data_loader import parse_movie_title


def test_inverts_simple_trailing_article():
    assert parse_movie_title("American President, The (1995)") == (
        "The American President",
        1995,
    )


def test_inverts_with_foreign_alt_title_preserved():
    assert parse_movie_title(
        "City of Lost Children, The (Cité des enfants perdus, La) (1995)"
    ) == ("The City of Lost Children (Cité des enfants perdus, La)", 1995)


def test_does_not_invert_mid_title_article():
    assert parse_movie_title("Cry, the Beloved Country (1995)") == (
        "Cry, the Beloved Country",
        1995,
    )


def test_no_article_left_unchanged():
    assert parse_movie_title("Twelve Monkeys (a.k.a. 12 Monkeys) (1995)") == (
        "Twelve Monkeys (a.k.a. 12 Monkeys)",
        1995,
    )


def test_missing_year_returns_none():
    assert parse_movie_title("Terrible Joe Moran") == ("Terrible Joe Moran", None)
