# Recommendation Engine — Prototype (Issue #14)

Requirements: FR-04, FR-05, FR-08 (High); supports FR-10 (Medium) and NFR-02 (Performance).

This is the first version of the engine. It builds the movie feature vectors
and gives personalized recommendations. The full engine comes in later weeks,
and week 10 adds "More Like This" (FR-10), which reuses the same vectors and
the same cosine similarity.

## Approach

**Content-based filtering**, not collaborative filtering. Each movie is
described by its genres. A user's taste is described by the genres of the
movies they rated. Recommendations are the movies whose genres are most
similar to that taste, measured with **cosine similarity**.

Only the user's own data is used for personalization: their ratings
(`ratings` table) and, since #35, the favorite genres they picked during
onboarding (`user_favorite_genres` table).
`movies.avg_rating`, the MovieLens community average, is used only for display
in the UI and as a popularity signal on the onboarding screen. It is **not**
part of the recommendation calculation.

## Code layout

The engine sits in the business-logic layer. Nothing in this issue touches the GUI.

| File | Responsibility | Uses the DB? |
|---|---|---|
| `src/recommendation/feature_vectors.py` | Genre vocabulary, `FeatureMatrix`, building and validating the vectors | No |
| `src/recommendation/profile.py` | User profile from a `{movie_id: rating}` dict, genre profile from the favorite genres and the blend of both (#35) | No |
| `src/recommendation/similarity.py` | `cosine_scores()` and `top_n()` ranking | No |
| `src/services/recommendation_service.py` | Loads the catalog through `MovieRepository` / `RatingRepository` (and the favorite genres through `FavoriteGenreRepository`, #35), caches the matrix, returns results | Yes (loading only) |
| `src/models/recommendation.py` | `Recommendation(movie, score)` and `RecommendationResult(personalized, items)` dataclasses returned to the GUI | No |

Only the service reads from the database, and it does so through the existing
repositories (and therefore the shared `Database` class). The math works on
plain Python and NumPy objects, so the same pieces serve:

- **FR-05**: `RecommendationService.recommend_for_user(user_id, n)` uses the saved ratings.
- **FR-08 (onboarding)**: `RecommendationService.recommend_from_ratings({movie_id: rating}, n)` uses the picks before they are saved.
- **FR-10 (week 10)**: `cosine_scores(matrix.vector_for(movie_id), matrix)` followed by
  `top_n(scores, matrix, n, exclude_ids={movie_id})`. No new math is needed;
  `test_movie_to_movie_similarity_reuses_the_same_pieces` already covers it.

## GUI interface (issue #17)

The Recommendations page (#25) needs only one call:

```python
result = recommendation_service.get_recommendations(user_id, n=10)
```

It returns a `RecommendationResult`:

| Field | Type | Meaning |
|---|---|---|
| `personalized` | `bool` | `True`: ranked from the user's profile: their ratings (FR-05), their favorite genres (FR-08, #35) or both. `False`: the Popular fallback (FR-08). |
| `items` | `list[Recommendation]` | Best first. Can be shorter than `n` if the catalog runs out. |
| `items[i].movie` | `Movie` | Everything a card needs: `title`, `release_year`, `poster_path`, `genres`, `avg_rating`, `synopsis`, `cast_names`. |
| `items[i].score` | `float \| None` | Cosine similarity from 0.0 to 1.0 for personalized results; `None` for Popular. |

**Which mode the user gets (#35).** The service reads `users.onboarding_complete`,
the saved ratings and the saved favorite genres on every call. Two inputs
can build the profile:

- **Usable ratings**: only counted once `onboarding_complete` is true (the M2
  design: onboarding asks for five ratings), and only ratings of movies in the
  matrix.
- **Usable favorite genres**: the saved favorites minus `EXCLUDED_GENRES`
  (`IMAX`, `(no genres listed)`), and only genres that are columns of the
  matrix. A user who picked only excluded genres has no favorites.

| Usable ratings | Usable favorites | Profile | `personalized` |
|---|---|---|---|
| yes | yes | blend of both (see *Favorite genres* below) | `True` |
| yes | no | ratings only (same as before #35) | `True` |
| no | yes | favorite genres only | `True` |
| no | no | none → Popular: the most-rated eligible movies (`rating_count >= 50`) | `False` |

- When onboarding is incomplete and no favorite genre counts, the service goes
  to Popular **without building the feature matrix**, so it answers right
  away.
- If there is a profile but no personalized movie is left because the user
  already rated every movie in the matrix → Popular (#20). If that is empty
  too, the result is `personalized=False` with an empty `items` list.
- In every mode, movies the user already rated are never returned, even when
  the profile comes only from the favorite genres.
- A service built without `favorite_genre_repository` (the argument is
  optional) behaves exactly as before #35: favorites are ignored.

The onboarding flow is in charge of setting `onboarding_complete` (favorite
genres saved and five distinct movies rated).

**Errors**, following the project's error contract:

| Exception | When | Suggested UI |
|---|---|---|
| `ValueError` | `n < 1`, or the user does not exist | `QMessageBox.warning` |
| `RuntimeError` | The catalog cannot be prepared, or the service was built without a `UserRepository` | `QMessageBox.critical` |

**Wiring in `src/main.py`** (done by the GUI integration, not in #17):

```python
recommendation_service = RecommendationService(
    movie_repository, rating_repository, user_repository=user_repository,
    favorite_genre_repository=favorite_genre_repository,
)
```

Notes for the GUI:

- Pass `user_id`, not a `User` object. The service reads
  `onboarding_complete` fresh, so the result is right even if the `User` kept
  in memory was loaded before onboarding finished.
- The first personalized call builds the feature matrix (about 0.22 s on
  ml-32m). Later calls reuse it (about 1.2 ms), and Popular takes about 10 ms.
  A loading state on the first call is enough. See
  [performance_baseline.md](performance_baseline.md).
- `popular(n, exclude_ids)` is also public, if a page only needs the Popular
  list.

## GUI data contract (#20)

Checked on 2026-11-01 against the real ml-32m catalog (`data/movies.db`), in
both modes, for a user who finished onboarding with five ratings and for a
new user. Every item had a title and at least one genre, every `poster_path`
that is set pointed to an existing file, scores were Python `float`s from 0.0
to 1.0, Popular scores were `None`, and no movie appeared twice or came back
after the user rated it.

### What each item gives a card

| Card element | Source | Always present? | What the GUI should do |
|---|---|---|---|
| Title | `movie.title` | Yes | Show as is. The year is not part of the title. |
| Year | `movie.release_year` | No: `None` for 46 of 16,034 eligible movies | Leave the year out; don't show "None" or "(0)". |
| Genres | `movie.genres` | Yes (sorted list, never empty on ml-32m) | Join with `", "`. May include `IMAX` or `(no genres listed)`, see below. |
| Poster | `movie.poster_path` | No: `None` for 179 eligible movies | A path relative to the dataset root (`assets/posters/318.jpg`), not a URL. Resolve it against `dataset_root` like `MovieCard` does, and show a placeholder when it is `None`. |
| Score | `item.score` | Only when `result.personalized` is true | `float` from 0.0 to 1.0. `None` for Popular, so check `result.personalized` (or `score is not None`) before formatting it. |
| Synopsis | `movie.synopsis` | No: `None` for 176 eligible movies | Hide the field or show a short placeholder. |
| Community rating | `movie.avg_rating` | Yes for eligible movies | MovieLens average, for display only. Not the user's rating, and not the score. |

`MovieCard` already handles a missing poster ("No Poster") and empty genres
("Unknown"). It does not show a score, so the Recommendations page has to add
it if it wants one.

### The list as a whole

- **Order**: best first. Personalized items are sorted by score, ties by
  popularity (see *Similarity and ranking*). Popular items are sorted by
  number of ratings.
- **Length**: up to `n`. It can be shorter, and it can be empty, when the user
  has rated almost every eligible movie. An empty list always comes with
  `personalized=False`, so the page only needs one "nothing to show" message.
- **Ties**: on ml-32m, many items in a row can have exactly the same score
  (the top 3 for the onboarding user above all scored 0.9217). If the page
  shows scores, equal numbers next to each other are expected, not a bug.
- **Score 0.0**: with a large `n`, the end of a personalized list can contain
  movies with score 0.0 (no genre in common with the user). With `n=20000`,
  the onboarding user above got 14,668 items with a score above 0.0 before
  the first 0.0 (1,274 of the 15,942 items scored 0.0), so the default `n=10`
  is far from it. See *No minimum score* below.

### Small catalog

- **No eligible movies at all**: personalized mode raises `RuntimeError`
  (the matrix cannot be built), and Popular returns an empty list.
- **Fewer eligible movies than `n`**: both modes return fewer items.
- **User rated every movie in the matrix**: falls back to Popular, which can
  still contain eligible movies outside the matrix (see next section).

### `IMAX` and `(no genres listed)`: a UI decision

`movie.genres` comes straight from the catalog. The engine ignores `IMAX` and
`(no genres listed)` when it builds vectors, but the service does **not**
remove them from `movie.genres`. That way a movie shows the same genres on
the Recommendations page as in the catalog and the detail window.

- 172 eligible movies have `IMAX` among other genres, including popular ones
  such as *The Dark Knight*, *Inception*, *Apollo 13* and *The Lion King*.
- 87 eligible movies have **only** non-genre labels. They never appear in
  personalized results (they are not in the matrix), but they can appear in
  Popular, where `MovieCard` would show `Genres: (no genres listed)` or
  `Genres: IMAX`.

Whether to hide these labels is a decision for the GUI (#25). If it does, it
should filter them on display only, and do the same in every window.

## Feature vector

### Features (checklist item 1)

The only feature is **genre**, taken from the `genres` / `movie_genres` tables
(the MovieLens genre list). Synopsis, cast and release year are not used yet.

### Structure (checklist item 2)

- **Multi-hot**: one column per genre, `1` if the movie has that genre, `0` if it doesn't.
- **Columns** are the genres in alphabetical order, so the layout is always the same.
- On the real ml-32m catalog the vector has **18 dimensions**:

  `Action, Adventure, Animation, Children, Comedy, Crime, Documentary, Drama,
  Fantasy, Film-Noir, Horror, Musical, Mystery, Romance, Sci-Fi, Thriller, War, Western`

  Eligible movies use **20** genre labels in the database. Two of them are
  excluded as dimensions (see below), which leaves 18.

Example, *Scream* (`Horror|Mystery|Thriller`): 1 in the Horror, Mystery and
Thriller columns, 0 everywhere else.

### Matrix (checklist item 3)

All vectors are stacked into one NumPy matrix, `FeatureMatrix.vectors`
(shape `movies × 18`, `uint8`). A second copy, `FeatureMatrix.normalized`, has
each row scaled to length 1. The matrix is built **once**, the first time the
service needs it, and stays in memory for the rest of the session. On ml-32m
the first call, including loading the catalog, takes about 0.22 s, and the
matrix uses about 2.3 MB.

### Validation (checklist item 4)

`validate_feature_matrix()` runs every time the matrix is built and checks:

- the shape is `(movies, dimensions)` for both the raw and the normalized matrix
- the values are only 0 and 1
- no excluded genre is a column
- no row is all zeros
- no movie appears twice
- every normalized row has length 1

If any check fails, the service raises `RuntimeError`, following the project's
error contract: bad catalog data is not something the user can fix.

## Assumptions

### Excluded genres

| Genre | Why it is not a dimension |
|---|---|
| `(no genres listed)` | Means the genre is unknown, not a kind of movie. Two unrelated movies with no listed genre would look identical. |
| `IMAX` | A screening format, not a genre. It says nothing about the content. |

A movie that has one of these labels plus real genres keeps its real genres.
For example, *Planet Earth* (`Documentary|IMAX`) is a Documentary vector.

### Eligibility: at least 50 ratings

Only movies with `rating_count >= 50` (`MIN_RATINGS`) can be recommended. On
ml-32m that is **16,034** movies, out of 87,585 in the full catalog. The
threshold leaves out movies that almost nobody has seen. Catalog search and
browsing still cover every movie.

### Movies left with an all-zero vector

An eligible movie whose only genres are excluded ones ends up with a vector of
all zeros. Cosine similarity divides by the length of the vector, so these
movies are **removed from the matrix** (listed in `FeatureMatrix.excluded_ids`)
and are never recommended. On ml-32m, **87 eligible movies** are excluded this
way, which leaves **15,947** movies in the matrix.

If a user rates one of these movies, or a movie below the threshold, that
rating is ignored when building the profile. If none of the user's ratings
can be used, the service raises `ValueError` with a message asking the user to
rate more popular movies.

### User profile: weighted by rating

The profile is the average of the vectors of the movies the user rated,
weighted by the user's rating (0.5–5.0):

```
profile = Σ (rating_i × vector_i) / Σ rating_i
```

Each value of the profile is the share of the user's rating weight that went
to that genre. For example, with Halloween (Horror) 5.0, The Shining (Horror)
4.5 and Grumpier Old Men (Comedy|Romance) 1.0, Horror is 9.5 / 10.5 ≈ 0.90,
and Comedy and Romance are 1.0 / 10.5 ≈ 0.10 each.

### Favorite genres (FR-08, #35)

The favorite genres become a **genre profile**: a multi-hot vector over the
same columns as the matrix (1 for each usable favorite genre, 0 otherwise).
For example, a user who picked Horror and IMAX gets a 1 in the Horror column
only.

When the user also has usable ratings, both profiles are **scaled to length
1 first** and then blended:

```
profile = (1 − w) × ratings_profile / ‖ratings_profile‖ + w × genre_profile / ‖genre_profile‖
w = FAVORITE_GENRE_WEIGHT = 0.3   (src/recommendation/profile.py)
```

- **Why normalize first.** The rating profile is an average of 0/1 vectors
  and the genre profile is a raw 0/1 vector, so their lengths depend on how
  many genres each one has. Cosine similarity ignores length, but a weighted
  sum does not: without normalizing, the same `w` would mean something
  different for every user.
- **Why 0.3.** Ratings are concrete evidence of taste, so they keep most of
  the weight (0.7). The favorites still pull the results toward the genres
  the user picked: on the sample catalog, a user who rated two family movies
  and picked Horror gets Horror movies with a positive score, where the
  ratings alone gave them 0.0.
- `blend_profiles(..., weight)` accepts any weight from 0.0 (ratings only) to
  1.0 (favorites only), so the constant can be tuned without touching the
  service.

### Similarity and ranking

- **Score** = cosine similarity between the profile and each movie vector. All
  values are non-negative, so scores go from 0.0 (no genre in common) to 1.0
  (same genre mix).
- **Already-rated movies** are never recommended.
- **Ties**: with only 18 genres, many movies have the same genre combination
  and the same score. On ml-32m, a user who rated five popular movies gets a
  top 5 where all five movies tie. Ties are broken by a **stable sort** that
  keeps the matrix order, and the matrix is sorted by `rating_count` (most
  ratings first, then `movie_id`). The tie-breaker is therefore a **popularity
  signal (number of ratings), not `avg_rating`**: among equally similar
  movies, the one more people have seen comes first.

## Performance (NFR-02)

- The matrix is built once and cached by `RecommendationService`.
- Rows are normalized ahead of time, so scoring every movie is a single matrix
  product (`normalized @ query`) with no Python loop over movies. Ranking is
  also vectorized (`np.argsort` with a mask for excluded movies).
- On ml-32m, one recommendation over 15,947 movies takes about **0.5 ms**
  after the one-time load. `test_real_catalog_recommendations_are_fast` checks
  this against a generous 0.5 s bound. It only runs when `data/movies.db` is
  present.
- The full `get_recommendations` call, including the database reads for the
  user and their ratings, takes about 1.2 ms warm and 0.22 s cold. These
  numbers come from `scripts/benchmark_recommendations.py`; the measurement,
  environment and method are in
  [performance_baseline.md](performance_baseline.md), the reference for #21
  and #29.
- Scenario **(e)** of the benchmark (#35) measures the blended profile with
  the matrix cached: about **2.4 ms** median, against about 1.8 ms for (b) in
  the same run. Scenarios (a)–(d) were not changed, so they stay comparable
  with the baseline.

## Known limitations of the prototype

- **Many movies tie on score.** With only 18 binary genres, many movies have
  exactly the same vector and therefore the same score. With real profiles on
  ml-32m, all of the top 5 recommendations had the same score. In practice,
  the `rating_count` tie-breaker decides the order, so the top of the list
  leans toward the most-rated movies in the user's favorite genre mix.
  **Possible improvement for week 10:** weight rare genres more than common
  ones (TF-IDF style, e.g. `log(movies / movies_with_genre)`). Film-Noir (148
  eligible movies) would then count more than Drama (7,499), which spreads the
  scores out and makes a shared rare genre a stronger signal. This only
  changes how `FeatureMatrix.vectors` is built; the profile, `cosine_scores`
  and `top_n` stay the same. It would replace the 0/1 values, so
  `validate_feature_matrix` would need to check non-negative weights instead.
- **Low ratings still add to the profile.** Every rating is a positive weight,
  so a movie rated 0.5 still pulls the profile toward its genres, just less
  than a 5.0 does. In the example above, the 1.0 for Grumpier Old Men still
  gives Comedy and Romance about 0.10 each in the profile. The profile never
  learns that a user *dislikes* a genre. A later version could center the
  ratings on the user's average, so low ratings push the profile away from a
  genre.
- **Genre only.** Two movies with the same genres can't be told apart except by
  the popularity tie-breaker. Synopsis, cast or year could be added as extra
  columns later without changing the profile or similarity code.
- **No minimum score.** If n is large, movies with score 0 (no genre in common)
  can appear at the end of the list.
- **Catalog loading uses `get_popular_movies(limit=-1, min_ratings=50)`.** In
  SQLite, `LIMIT -1` means "no limit", so this returns every eligible movie
  without changing `MovieRepository`. **Possible improvement, to coordinate
  with Pablo:** add a `get_eligible_movies(min_ratings=50)` method to
  `MovieRepository` so the intent is explicit and does not depend on this
  SQLite behavior.

## Tests

| File | What it covers |
|---|---|
| `tests/test_feature_vectors.py` | Vector dimension, 0/1 values, excluded genres, movies without valid genres removed, row order, validation errors, real-catalog check (18 dimensions) |
| `tests/test_recommendation.py` | Weighted profile, cosine scores, rated movies excluded, Horror fan gets Horror movies, tie-breaker, reuse for FR-10 |
| `tests/test_recommendation_service.py` | End-to-end on a temporary DB, ineligible movies (< 50 ratings) never recommended, onboarding without saved ratings, matrix cached, `get_recommendations` in both modes, NFR-02 timing on the real DB |
| `tests/test_recommendation_entry_point.py` | `get_recommendations` with mock repositories: mode chosen by `onboarding_complete`, rated movies excluded in every mode, fallback to Popular when no profile can be built or no personalized movie is left (#20), errors |
| `tests/test_recommendation_favorites.py` | Favorite genres (#35): genre profile, excluded and unknown genres, blend formula and weight, and the decision table of `get_recommendations` (genre-only, ratings-only, blended, excluded-only favorites, Popular fallback, rated movies excluded), plus one end-to-end check on a temporary DB |
| `tests/test_recommendation_popular.py` | `popular()` with mock repositories: order, no score, threshold, exclusions, no matrix built |
| `tests/test_recommendation_models.py` | `Recommendation` and `RecommendationResult` defaults |

The sample catalog is in `tests/conftest.py` (`sample_movies` fixture). No
test depends on the real `ratings` table having data.
