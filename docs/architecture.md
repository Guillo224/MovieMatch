# System Architecture

## Overview

The Movie Recommendation System is a desktop application developed in Python. The application uses PyQt6 for the graphical user interface and SQLite for local data storage.

The system is organized into separate layers to keep the user interface, application logic, and database operations independent from one another. This structure allows individual components to be developed and tested separately.
git diff docs/architecture.md
## Application Architecture

The current application follows a layered architecture:

1. **User Interface Layer (`src/ui/`)**
   - Contains the PyQt6 windows displayed to the user.
   - Collects user input and displays application responses.
   - Does not directly access the database.

2. **Service Layer (`src/services/`)**
   - Contains application and authentication logic.
   - `AuthService` handles user registration, login validation, and password hashing.

3. **Repository Layer (`src/database/`)**
   - Handles communication with the SQLite database.
   - `UserRepository` creates and retrieves user records.

4. **Model Layer (`src/models/`)**
   - Defines application data objects.
   - The `User` model represents a registered application user.

Current authentication data flow:

PyQt6 UI → AuthService → UserRepository → SQLite

This separation reduces dependencies between components and allows the application logic and database operations to be tested independently from the GUI.

## Recommendation Engine

The recommendation engine architecture will be documented as the recommendation functionality is implemented.

## User Interface

The graphical user interface is implemented using PyQt6.

The current authentication interface contains:

- `LoginWindow` — allows an existing user to enter a username and password.
- `RegisterWindow` — allows a new user to create an account using a username, password, and password confirmation.
- Navigation between the login and registration windows is implemented using PyQt signals.

User-facing validation and application errors are displayed through PyQt message dialogs.

The UI communicates with `AuthService` rather than performing authentication or database operations directly.

## Database

SQLite is used for local application data storage.

The user-management system currently defines a `users` table containing:

- `user_id` — integer primary key generated automatically.
- `username` — unique username used for authentication.
- `password_hash` — cryptographic representation of the user's password.
- `password_salt` — randomly generated salt used during password hashing.

Passwords are never intentionally stored as plaintext. `AuthService` uses PBKDF2-HMAC-SHA256 with a randomly generated salt before user credentials are passed to the repository for storage.

SQLite database files are generated locally at runtime and excluded from version control through `.gitignore`.

## Data Flow

### User Registration

1. The user enters a username and password in `RegisterWindow`.
2. The interface verifies that the password confirmation matches.
3. `AuthService` validates the provided username and password.
4. A random salt is generated.
5. The password is hashed using PBKDF2-HMAC-SHA256.
6. `UserRepository` inserts the username, password hash, and salt into SQLite.
7. The interface displays either a success message or an appropriate error message.

### User Login

1. The user enters credentials in `LoginWindow`.
2. `AuthService` retrieves the corresponding user through `UserRepository`.
3. The stored password salt is retrieved.
4. The entered password is hashed using the stored salt.
5. The generated hash is compared with the stored password hash.
6. Successful authentication returns the corresponding `User` object.
7. Invalid credentials produce an error that is handled by the user interface.

### Exception Handling

Expected errors are handled using Python `try`/`except` blocks.

Database constraint and SQLite errors are handled by the repository layer and converted into application-level exceptions when appropriate. The service layer validates user input and authentication. The PyQt6 interface catches these exceptions and displays user-friendly messages instead of allowing the application to terminate unexpectedly.