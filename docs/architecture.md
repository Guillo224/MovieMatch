# System Architecture

## Overview

MovieMatch is a desktop movie recommendation application developed in Python using PyQt6 for its graphical user interface and SQLite for local data storage.

The application follows a layered architecture that separates the user interface, business logic, database operations, and data models. This organization improves maintainability, testability, and collaboration among team members.

The currently integrated application supports user authentication, account management, movie catalog browsing, title searches, genre filtering, pagination, movie-detail viewing, and movie poster display.

The recommendation system and user-preference onboarding are being developed as additional components.

## Application Architecture

The application consists of four primary layers.

### 1. User Interface Layer (`src/ui/`)

Contains PyQt6 windows and reusable widgets responsible for collecting user input and presenting information.

Main components:

- `LoginWindow` — authenticates existing users.
- `RegisterWindow` — registers new users.
- `AccountWindow` — manages logout and account deletion.
- `CatalogWindow` — displays movies, search controls, genre filters, and pagination.
- `MovieCard` — displays individual movie summaries and emits selection signals.
- `MovieDetailWindow` — displays detailed movie metadata, posters, cast information, and synopsis.

The interface uses PyQt signals to communicate between components and delegates application operations to the appropriate services or repositories.

### 2. Service Layer (`src/services/`)

Contains application logic and coordinates operations between the user interface and persistence layer.

- `AuthService` — handles registration, authentication, password hashing, verification, and account deletion.
- `CatalogService` — retrieves movie information for the detail interface.

Additional services for ratings, watchlists, and recommendations are developed separately and will be integrated into the user interface as their workflows are completed.

Authentication uses bcrypt with a work factor of 12.

### 3. Repository Layer (`src/database/`)

Provides access to SQLite databases.

- `UserRepository` — creates, retrieves, and deletes user records.
- `MovieRepository` — retrieves and searches movies and their metadata.

The application also contains repository components for ratings and watchlists.

Repositories encapsulate SQL operations and provide reusable data-access methods.

### 4. Model Layer (`src/models/`)

Defines the data objects exchanged between application components.

- `User` — represents a registered user.
- `Movie` — represents a movie and its associated metadata.

Separating models from database operations allows application components to work with structured objects rather than raw SQL results.

## Architecture Diagram

```mermaid
flowchart TD
    A["main.py - Application Controller"]

    B["Authentication and Account GUI"]
    C["CatalogWindow"]
    D["MovieCard"]
    E["MovieDetailWindow"]

    F["AuthService"]
    G["CatalogService"]

    H["UserRepository"]
    I["MovieRepository"]

    J[("User SQLite Database")]
    K[("MovieLens SQLite Database")]
    L["External Poster Assets"]

    A --> B
    A --> C
    A --> E

    B --> F
    F --> H
    H --> J

    C --> I
    C --> D

    D -->|"movie_selected(movie_id)"| C
    C -->|"movie_selected(movie_id)"| A
    A -->|"show_movie(movie_id)"| E

    E --> G
    G --> I
    I --> K

    D --> L
    E --> L
```

## User Interface

### Authentication and Account Management

The application begins with `LoginWindow`.

Users may register through `RegisterWindow` or authenticate with existing credentials.

After successful authentication, `LoginWindow` emits `login_successful(user)`, and `main.py` opens `CatalogWindow`.

Authenticated users can access `AccountWindow` using the **My Account** button in the catalog.

Account management provides logout and account deletion functionality.

### Movie Catalog

`CatalogWindow` provides the primary movie-browsing interface.

Implemented functionality includes:

- Movie title searches.
- Genre filtering.
- Paginated results.
- Movie posters and placeholder text.
- Release year, genres, and average rating.
- Navigation to movie details.
- Navigation to account management.

Movie results are presented using reusable `MovieCard` widgets.

### Movie Detail Window

Selecting a movie card emits a signal containing the movie's ID.

`CatalogWindow` forwards the selected ID to the application controller in `main.py`.

The controller invokes `MovieDetailWindow.show_movie(movie_id)`.

`MovieDetailWindow` uses `CatalogService` to retrieve the selected movie and displays:

- Movie title.
- Release year.
- Average rating and rating count.
- Genres.
- Cast information.
- Synopsis.
- Movie poster.

Missing optional metadata is handled through fallback text.

If a poster is unavailable or cannot be loaded, the interface displays **No Poster**.

The detail window remains separate from the catalog and is hidden when the user logs out.

## Database

MovieMatch uses SQLite for persistent application data.

### User Database

The user repository stores account information, including:

- User ID.
- Username.
- Password hash.
- Password salt compatibility field.
- Onboarding completion status.
- Account creation timestamp.

Passwords are never intentionally stored as plaintext.

bcrypt hashes contain the algorithm identifier, cost factor, salt, and password hash.

The `password_salt` field remains in the schema for compatibility and is stored as an empty string for bcrypt-generated hashes.

### Movie Database

The movie catalog uses a local SQLite database populated from the MovieLens dataset and enriched movie metadata.

The external dataset is configured using the `MOVIEMATCH_DATA_ROOT` environment variable.

The application resolves the movie database from:

`<dataset_root>/data/movies.db`

Movie posters are loaded from paths associated with movie records, resolving relative paths against the dataset root.

The dataset and poster assets are stored outside the source-code repository.

### Current Database Configuration

The integrated application currently initializes the user repository using its default local database configuration and the movie repository using the external MovieLens database.

This separation must be considered when integrating features that associate user accounts with movie ratings, watchlists, or preferences.

## Recommendation Engine

MovieMatch is designed to provide content-based movie recommendations using movie features and similarity calculations.

The planned user experience includes:

- Favorite-genre selection.
- Ratings for at least five popular movies.
- Personalized recommendations after onboarding requirements are satisfied.
- A Popular fallback while onboarding is incomplete.

The recommendation components are developed separately from the GUI, allowing recommendation algorithms and database operations to be tested independently.

Integration of the complete onboarding and recommendation workflow remains an upcoming development task.

## Data Flow

### User Registration

1. The user enters a username and password in `RegisterWindow`.
2. The interface validates password confirmation.
3. `AuthService` validates the submitted credentials.
4. `UserRepository` checks for existing usernames.
5. bcrypt generates a salt and hashes the password.
6. The repository stores the account information in SQLite.
7. The interface displays the appropriate result.

### User Login

1. The user enters credentials in `LoginWindow`.
2. `AuthService` retrieves the corresponding user.
3. bcrypt verifies the entered password against the stored hash.
4. Successful authentication returns the corresponding `User` object.
5. `LoginWindow` emits `login_successful(user)`.
6. `main.py` opens `CatalogWindow`.
7. The user can browse movies or access account management.

### Movie Catalog Search

1. The user enters a search term or selects a genre.
2. `CatalogWindow` requests matching movies from `MovieRepository`.
3. The repository queries the SQLite movie database.
4. Matching movie records are returned.
5. `CatalogWindow` creates a `MovieCard` for each result.
6. Each card displays the available movie information and poster.
7. Pagination allows the user to browse additional results.

### Movie Detail Selection

1. The user clicks a `MovieCard`.
2. The card emits `movie_selected(movie_id)`.
3. `CatalogWindow` forwards the selection signal.
4. `main.py` calls `MovieDetailWindow.show_movie(movie_id)`.
5. `CatalogService` retrieves the movie through `MovieRepository`.
6. The detail window displays metadata and the associated poster.
7. Missing metadata and unavailable posters are handled gracefully.

### Account Deletion

1. The user opens `AccountWindow`.
2. The user enters their password and requests account deletion.
3. A confirmation dialog warns that deletion is permanent.
4. `AuthService` verifies the user's credentials.
5. `UserRepository` deletes the account record.
6. Related records are removed according to applicable database constraints.
7. The application returns to the login screen.

### User Logout

1. The user selects **Log Out** in `AccountWindow`.
2. The account window emits `logout_requested`.
3. `main.py` hides the catalog and movie-detail windows.
4. The application returns to `LoginWindow`.
5. Authentication is required to access the application again.

## Exception Handling

Expected application errors are handled using Python `try`/`except` blocks.

The repository layer handles database-related errors and converts them into application-level exceptions where appropriate.

The service layer validates operations and coordinates business logic.

The PyQt6 interface displays user-friendly error messages through dialogs rather than allowing expected failures to terminate the application.

Missing movie metadata and unavailable poster files are handled without interrupting normal catalog navigation.

## Testing and Continuous Integration

MovieMatch uses pytest for automated testing and pytest-qt for GUI interaction testing.

Tests cover authentication, repositories, services, catalog behavior, movie-detail display, poster loading, and GUI navigation.

GitLab CI automatically runs the test suite using a Python 3.14 Docker environment.

The CI configuration installs application and development dependencies, provides required Linux libraries for PyQt6, and uses the `QT_QPA_PLATFORM=offscreen` setting to support headless GUI tests.

The automated suite is executed with:

`python -m pytest -q`

The CI pipeline helps detect regressions before new features are merged into the main branch.


### Service Exception Boundary

The application follows a layered architecture:

UI → Services → Repositories

The UI must not import directly from the database layer.

CatalogService, RatingService, and WatchlistService use the shared
`src/services/error_handling.py` context manager to translate repository-level
DatabaseError exceptions into service-layer exceptions before they reach the UI.
Call sites can provide specific mappings for errors such as missing movies and
invalid ratings; other DatabaseError instances become ServiceError.

The service exception hierarchy includes:

- ServiceError: Base exception for service-layer failures.
- MovieNotFoundError: Indicates that a requested movie does not exist.
- InvalidRatingError: Indicates that a rating violates supported
  application rules.

Translated exceptions preserve their original messages and causes
through exception chaining. Unrelated programming errors are not
intercepted by the service exception handlers.

MovieDetailWindow handles service-layer exceptions without importing
persistence-layer exceptions directly.

An AST-based architecture test prevents direct database imports
within the UI package, including absolute and relative imports.

Service and GUI tests verify exception translation, exception
chaining, repository interactions, error dialogs, and failure
handling during rating and watchlist operations.
