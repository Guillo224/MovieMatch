
# System Architecture

## Overview

MovieMatch is a desktop movie recommendation application developed
in Python using PyQt6 for its graphical user interface and SQLite
for persistent data storage.

The application follows a layered architecture that separates
presentation, business logic, database operations, and data models.

This separation improves maintainability, testability, component
reuse, and collaboration among team members.

The integrated application supports authentication, account
management, movie catalog browsing, movie ratings, watchlists,
preference onboarding, personalized recommendations, and
similar-movie discovery.

## Application Architecture

### 1. User Interface Layer (`src/ui/`)

Contains PyQt6 windows and reusable widgets responsible for
collecting user input and presenting application information.

#### Application Windows

| Component | Responsibility |
|---|---|
| `LoginWindow` | Authenticates existing users |
| `RegisterWindow` | Registers new users |
| `CatalogWindow` | Provides movie browsing, title searches, genre filtering, and pagination |
| `MovieDetailWindow` | Displays movie metadata, ratings, watchlist actions, and similar movies |
| `RecommendationsWindow` | Displays personalized or popular movie recommendations |
| `OnboardingWindow` | Collects favorite movie genres |
| `MovieRatingOnboardingWindow` | Collects initial movie ratings and displays onboarding progress |
| `AccountWindow` | Displays account information, saved-movie statistics, watchlist previews, logout, and account deletion |
| `WatchlistWindow` | Displays the authenticated user's complete watchlist |

#### Reusable Components and Utilities

| Component | Responsibility |
|---|---|
| `MovieCard` | Displays movie information and emits movie-selection signals |
| `PasswordField` | Provides password input and visibility controls |
| `KeyboardButton` | Supports consistent keyboard button activation |
| `MovieListNavigator` | Coordinates keyboard navigation between movie cards |
| `StyledWidget` | Provides reusable styled-widget rendering |
| `AuthBrandPanel` | Provides shared branding for authentication windows |
| `theme.py` | Defines application-wide colors, typography, stylesheets, and visual constants |
| `window_utils.py` | Provides reusable window-transition behavior |
| `layout_utils.py` | Provides shared layout-clearing operations |
| `movie_card_utils.py` | Provides reusable movie-card construction and signal connections |

The interface communicates through PyQt signals and delegates
application operations to services.

UI components do not directly import database-layer components.

### 2. Service Layer (`src/services/`)

Contains application logic and coordinates operations between
the interface and persistence layer.

| Component | Responsibility |
|---|---|
| `AuthService` | Registration, authentication, password hashing, verification, and account deletion |
| `CatalogService` | Movie searches, genre retrieval, and movie details |
| `RatingService` | Rating validation, storage, retrieval, and removal |
| `WatchlistService` | Watchlist membership, retrieval, addition, removal, and toggling |
| `RecommendationService` | Personalized recommendations, popular recommendations, and similar-movie discovery |

Authentication uses bcrypt with a work factor of 12.

At registration, `AuthService._validate_password` requires at
least eight characters, no more than 72 UTF-8 bytes (bcrypt's
limit), an uppercase and a lowercase letter, a digit (0-9), a
symbol from `@ ! # $ % &`, and a password different from the
username (case-insensitive). The rules are module-level constants
in `auth_service.py`; `RegisterWindow` reads them for its hint
instead of repeating them. A failed check returns one message that
lists every unmet rule. Login and account deletion only enforce the
72-byte limit, so accounts created under the older rules still work.

Movie ratings support half-star increments from 0.5 to 5.0.

### 3. Repository Layer (`src/database/`)

Provides access to SQLite and encapsulates SQL operations.

| Component | Responsibility |
|---|---|
| `UserRepository` | Creates, retrieves, and deletes user records |
| `MovieRepository` | Retrieves and searches movie records and metadata |
| `RatingRepository` | Stores and retrieves user ratings |
| `WatchlistRepository` | Stores and retrieves saved movies |
| `FavoriteGenreRepository` | Stores and retrieves user genre preferences |
| `BaseRepository` | Provides shared initialization for applicable repositories |

Repositories provide reusable data-access methods and isolate
database operations from presentation and business logic.

### 4. Model Layer (`src/models/`)

Defines structured objects exchanged between application components.

Examples include:

- `User`: represents a registered user.
- `Movie`: represents a movie and its associated metadata.
- `Rating`: represents a user's rating of a movie.

Separating models from database operations allows components
to work with structured objects rather than raw SQL results.

## Architecture Diagram

```mermaid
flowchart TD
    MAIN["main.py - Application Controller"]

    subgraph UI["User Interface Layer"]
        AUTH["Login / Registration"]
        CAT["Movie Catalog"]
        DETAIL["Movie Details"]
        REC["Recommendations"]
        ONBOARD["Onboarding"]
        ACCOUNT["Account / Watchlist"]
        WIDGETS["Reusable Widgets and Theme"]
    end

    subgraph SERVICES["Service Layer"]
        AS["AuthService"]
        CS["CatalogService"]
        RS["RatingService"]
        WS["WatchlistService"]
        RECS["RecommendationService"]
    end

    subgraph REPOSITORIES["Repository Layer"]
        UR["UserRepository"]
        MR["MovieRepository"]
        RR["RatingRepository"]
        WR["WatchlistRepository"]
        GR["FavoriteGenreRepository"]
    end

    DB[("SQLite Database")]
    POSTERS["Local Poster Assets"]

    MAIN --> AUTH
    MAIN --> CAT
    MAIN --> DETAIL
    MAIN --> REC
    MAIN --> ONBOARD
    MAIN --> ACCOUNT

    AUTH --> AS
    ACCOUNT --> AS
    ACCOUNT --> WS
    CAT --> CS
    DETAIL --> CS
    DETAIL --> RS
    DETAIL --> WS
    DETAIL --> RECS
    REC --> RECS

    ONBOARD -->|"Signals"| MAIN
    MAIN --> RS
    MAIN --> CS
    MAIN --> GR
    MAIN --> UR

    AS --> UR
    CS --> MR
    RS --> RR
    WS --> WR

    RECS --> MR
    RECS --> RR
    RECS --> UR
    RECS --> GR

    UR --> DB
    MR --> DB
    RR --> DB
    WR --> DB
    GR --> DB

    WIDGETS --> POSTERS
    DETAIL --> POSTERS
```

The application controller initializes dependencies, connects
window signals, and coordinates application navigation.

Onboarding persistence is coordinated by the controller.
Individual UI windows remain independent of database repositories.

## Graphical User Interface

### Centralized Visual Theme

The application uses a consistent dark visual theme inspired by
MovieMatch's branding.

The theme centralizes:

- Application colors and accent colors.
- Typography and heading hierarchy.
- Button, input, and panel styling.
- Focus, hover, pressed, and disabled states.
- Scrollbar and movie-card presentation.

The theme is applied to the QApplication during initialization.

Centralizing visual configuration reduces repeated styling
definitions and allows future visual changes to be managed
from a shared module.

### Authentication

Login and registration use a shared authentication branding
component and reusable password fields.

The application supports keyboard-based form interaction,
accessible field descriptions, and password visibility controls.

Window-transition utilities preserve window geometry and
maximized or fullscreen state when navigating between the
authentication interfaces.

### Movie Catalog

The catalog supports:

- Title searches.
- Genre filtering.
- Paginated results.
- Movie poster display.
- Release year, genres, and average rating.
- Navigation to movie details.
- Navigation to recommendations and account management.

Catalog operations are delegated to CatalogService.

### Movie Card Presentations

MovieCard supports two presentation modes.

- `list`: horizontal presentation containing a poster and movie
  metadata. This remains the default presentation.
- `poster`: vertical presentation designed for compact movie
  collections and the account dashboard.

Both presentations share movie-selection signals, poster loading,
missing-poster handling, accessibility descriptions, and
keyboard activation.

### Movie Details

Selecting a movie opens MovieDetailWindow through the application
controller.

The detail interface displays:

- Movie title and release year.
- Average rating and rating count.
- Genres, cast information, and synopsis.
- Movie poster.
- Personal rating controls.
- Watchlist actions.
- Similar-movie recommendations.

Missing optional metadata is handled through fallback text.

Unavailable poster images display a No Poster placeholder.

Similar-movie recommendations are retrieved through a background
worker to avoid blocking the interface during recommendation
generation.

### Recommendations

RecommendationsWindow displays either personalized recommendations
or popular movies, depending on the user's available preferences
and recommendation eligibility.

Recommendation generation is performed through a background
worker.

The interface distinguishes loading, successful, empty, and
error states.

### User Onboarding

New users can establish their preferences through two stages:

1. Favorite-genre selection.
2. Initial movie ratings.

The interface displays onboarding progress and supports
navigation to the catalog before completing onboarding.
The rating stage can return to genre selection, and while
onboarding is incomplete the catalog offers to resume the
pending stage (`pending_onboarding_step` in
`src/services/onboarding_service.py`).

Saved ratings and preferences are used by the recommendation
system according to its eligibility and fallback rules.

### Account Management and Watchlist

AccountWindow provides a personal dashboard containing:

- Username and account information.
- Total saved-movie count.
- A horizontal preview of up to six saved movies.
- Navigation to the complete watchlist.
- Logout.
- Collapsible account settings.
- Password-confirmed account deletion.

WatchlistWindow displays the complete saved-movie collection.

Both interfaces reuse MovieCard and the shared movie-detail
window.

Sensitive password input is cleared when account settings
are collapsed or when leaving the account interface.


### Keyboard Accessibility Architecture

Keyboard accessibility is implemented at the presentation
layer using reusable components, Qt focus management,
event filters, and explicit navigation sequences.

#### Reusable Components

| Component | Implementation responsibility |
|---|---|
| `KeyboardButton` | Provides consistent Enter and Return activation while retaining native Space activation |
| `MovieCard` | Supports StrongFocus, accessible descriptions, mouse selection, and keyboard activation |
| `MovieListNavigator` | Coordinates directional navigation between movie cards |
| `PasswordField` | Provides independently focusable password input and visibility controls |
| `theme.py` | Defines consistent visual focus indicators across interactive controls |

#### Navigation Strategies

MovieListNavigator supports two collection orientations:

- Vertical: Up, Down, Home, and End navigation.
- Horizontal: Left, Right, Home, and End navigation.

Navigation is bounded by the first and last cards in the
collection. When a card receives focus, the associated
scroll area ensures that the focused card remains visible.

Genre selection uses a window-specific event filter to
support directional navigation across a three-column grid.

#### Focus Management

Application windows define explicit Tab sequences where
necessary to maintain predictable navigation.

Focus management includes:

- Initial focus when opening application windows.
- Forward and reverse Tab navigation.
- Focus restoration after applicable interface transitions.
- Exclusion of hidden and disabled controls.
- Automatic scrolling to focused movie cards.
- Navigator cleanup when movie collections are refreshed.
- Prevention of repeated activation from automatic key repetition.

#### Accessibility Metadata

Interactive components provide accessible names and
descriptions where appropriate.

Persistent form labels are associated with their respective
input fields through Qt's label buddy mechanism.

The centralized theme provides visible focus indicators
that distinguish keyboard focus from normal and hover states.

#### Verification

Keyboard interaction is verified using pytest-qt.

Automated tests cover:

- Forward and reverse Tab navigation.
- Enter, Return, and Space activation.
- Vertical and horizontal movie-card navigation.
- Home and End navigation.
- Collection boundary behavior.
- Automatic key repetition prevention.
- Escape navigation.
- Hidden account-setting controls.
- List and poster movie-card presentations.
- Password cleanup during account navigation.

Keyboard accessibility was included in the Phase 3 full
regression suite, which completed with 667 passing tests.


## Database

MovieMatch uses SQLite for persistent application data.

The integrated application resolves its database path using:

`<dataset_root>/data/movies.db`

The dataset root can be configured through the
`MOVIEMATCH_DATA_ROOT` environment variable.

The shared database stores movie metadata, user accounts,
ratings, watchlists, and favorite-genre preferences.

### User Accounts

Account records contain:

- User ID.
- Username.
- Password hash.
- Password salt compatibility field.
- Onboarding completion status.
- Account creation timestamp.

Passwords are never intentionally stored as plaintext.

bcrypt hashes contain the algorithm identifier, cost factor,
salt, and password hash.

The password_salt field remains in the schema for compatibility
and is stored as an empty string for bcrypt-generated hashes.

### Movie Data and Poster Assets

The movie catalog is populated from the MovieLens dataset and
enriched movie metadata.

Movie posters are loaded from paths associated with movie
records, resolving relative paths against the dataset root.

The dataset database and poster collection are distributed
separately from the source-code repository.

See `docs/schema_design.md` for additional database details.

## Recommendation Engine

MovieMatch provides content-based recommendations using movie
features, user ratings, favorite genres, and similarity
calculations.

The recommendation system supports:

- Rating-based personalization.
- Favorite-genre personalization.
- Blended rating and genre preferences.
- Popular-movie fallback.
- Similar-movie discovery.

Recommendation logic remains separate from the GUI, allowing
algorithms and database interactions to be tested independently.

See `docs/recommendation_engine.md` for implementation details
and `docs/performance_baseline.md` for performance measurements.

## Data Flow

### User Registration

1. The user enters a username and password.
2. RegisterWindow validates password confirmation.
3. AuthService validates the submitted credentials.
4. UserRepository checks for an existing username.
5. bcrypt generates the password hash.
6. The repository stores the account.
7. The interface displays the appropriate result.

### User Login

1. The user submits credentials through LoginWindow.
2. AuthService retrieves the corresponding account.
3. bcrypt verifies the submitted password.
4. Successful authentication returns a User object.
5. LoginWindow emits `login_successful(user)`.
6. The application controller evaluates onboarding status.
7. The appropriate onboarding or catalog interface opens.

### Movie Catalog Search

1. The user enters a title or selects a genre.
2. CatalogWindow requests matching movies from CatalogService.
3. CatalogService delegates retrieval to MovieRepository.
4. Matching movie records are returned.
5. CatalogWindow creates reusable MovieCard widgets.
6. Pagination allows additional results to be retrieved.

### Movie Detail Selection

1. The user activates a MovieCard.
2. The card emits `movie_selected(movie_id)`.
3. The containing interface forwards the selection.
4. The application controller opens the shared detail window.
5. CatalogService retrieves the movie.
6. MovieDetailWindow displays metadata and available actions.

### Movie Rating

1. The authenticated user selects a supported rating.
2. RatingService validates the rating.
3. RatingRepository persists the rating.
4. The interface refreshes the displayed personal rating.

### Watchlist Management

1. The authenticated user selects a watchlist action.
2. WatchlistService coordinates the requested operation.
3. WatchlistRepository updates the saved-movie records.
4. The interface refreshes watchlist membership.
5. The account dashboard and full watchlist retrieve updated
   collections when opened.

### Recommendation Generation

1. The user opens RecommendationsWindow.
2. A background worker requests recommendations.
3. RecommendationService evaluates available user preferences.
4. The service generates personalized recommendations or
   returns the appropriate popular-movie fallback.
5. The interface displays the resulting movie collection.

### Account Deletion

1. The user expands account settings.
2. The user enters their password and requests deletion.
3. A confirmation dialog warns that deletion is permanent.
4. AuthService verifies the submitted password.
5. UserRepository deletes the account.
6. Related records are removed according to applicable
   database constraints.
7. The application returns to LoginWindow.

### User Logout

1. The user selects Log Out.
2. AccountWindow emits `logout_requested`.
3. The controller clears the active user session and resets
   applicable user-specific interface state.
4. Authenticated interfaces are hidden or closed.
5. The application returns to LoginWindow.

## Exception Handling

Expected application failures are handled using Python
try/except blocks.

The repository layer handles database-related failures and
translates them into repository-level exceptions where appropriate.

The service layer validates operations and coordinates business
logic.

The interface presents user-friendly error messages and
fallback states for expected failures.

### Service Exception Boundary

The application follows the dependency direction:

`UI → Services → Repositories`

The UI must not import directly from the database layer.

CatalogService, RatingService, and WatchlistService use the shared
`src/services/error_handling.py` context manager to translate repository-level
DatabaseError exceptions into service-layer exceptions before they reach the UI.
Call sites can provide specific mappings for errors such as missing movies and
invalid ratings; other DatabaseError instances become ServiceError.

The service exception hierarchy includes:

- `ServiceError`: base exception for service-layer failures.
- `MovieNotFoundError`: indicates that a requested movie
  does not exist.
- `InvalidRatingError`: indicates an unsupported rating.

Translated exceptions preserve their original messages and
causes through exception chaining.

Unrelated programming errors are not intercepted by these
service exception handlers.

MovieDetailWindow handles service-layer exceptions without
importing persistence-layer exceptions directly.

An AST-based architecture test checks for direct database
imports within the UI package, including absolute and
relative imports.

## Testing and Continuous Integration

MovieMatch uses pytest and pytest-qt for automated testing.

Test coverage includes:

- Authentication and password validation.
- Repository operations and persistence.
- Service-layer behavior.
- Recommendation generation.
- Rating and watchlist management.
- Onboarding workflows.
- Movie metadata and poster rendering.
- Keyboard accessibility and navigation.
- Account management.
- Exception translation and architecture boundaries.
- GUI regression testing.

GitLab CI runs the automated test suite using a Python 3.14
Docker environment.

The CI configuration installs application and development
dependencies, provides required Linux libraries for PyQt6,
and uses QT_QPA_PLATFORM=offscreen for headless GUI testing.

The automated suite is executed with:

```bash
python -m pytest -q
```

### GUI Redesign Verification

The full local regression suite completed with 667 passing
tests following the Phase 3 GUI redesign.

This result represents the verified redesign branch before
its integration into the main branch.

The final integrated test count should be updated after
all remaining merge requests are completed.
