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
   - `AuthService` handles user registration, login authentication,
     password hashing and verification, and account deletion.
   - Uses bcrypt with a work factor of 12 to securely hash passwords.
   - Validates user input and verifies credentials before account deletion.

3. **Repository Layer (`src/database/`)**
   - Handles communication with the SQLite database.
   - `UserRepository` creates, retrieves, updates, and deletes user records.
   - Database operations are managed through the shared `Database` class.

4. **Model Layer (`src/models/`)**
   - Defines application data objects.
   - The `User` model represents a registered application user.

Current authentication data flow:

PyQt6 UI → AuthService → UserRepository → SQLite

This separation reduces dependencies between components and allows the application logic and database operations to be tested independently from the GUI.

## Recommendation Engine

The recommendation engine architecture will be documented as the recommendation functionality is implemented.

## User Interface

The current authentication and account-management interface contains:

- `LoginWindow` — allows existing users to authenticate using their
  username and password.
- `RegisterWindow` — allows new users to create an account using a
  username, password, and password confirmation.
- `AccountWindow` — allows authenticated users to log out or permanently
  delete their accounts after password verification.
- `main.py` — coordinates navigation between the login, registration,
  and account-management windows using PyQt signals.

After successful authentication, `LoginWindow` emits a signal containing
the authenticated `User` object. The application then opens
`AccountWindow` for that user.

Account deletion requires the user to re-enter their password and
confirm the operation through a PyQt message dialog.

User-facing validation and application errors are displayed through
PyQt message dialogs.

The UI communicates with `AuthService` rather than performing
authentication or database operations directly.

## Database

- `password_hash` — bcrypt password hash containing the algorithm
  identifier, cost factor, salt, and hashed password.
- `password_salt` — retained for compatibility with the shared database
  schema. For bcrypt-generated hashes, this field is stored as an
  empty string because bcrypt includes its salt within the hash.

Passwords are never intentionally stored as plaintext.

`AuthService` uses bcrypt with a work factor of 12 for password hashing.
Each password receives a randomly generated salt through bcrypt.

During authentication, bcrypt verifies the entered password against
the stored hash without requiring a separately stored salt.

SQLite database files are generated locally at runtime and excluded
from version control through `.gitignore`.

## Data Flow


### User Registration

1. The user enters a username and password in `RegisterWindow`.
2. The interface verifies that the password confirmation matches.
3. `AuthService` validates the username and password.
4. The service checks whether the username already exists.
5. bcrypt generates a random salt and hashes the password using a cost factor of 12.
6. `UserRepository` stores the username and bcrypt hash in SQLite.
7. The `password_salt` field is stored as an empty string for schema compatibility.
8. The interface displays a success message or an appropriate error.

### User Login

1. The user enters credentials in `LoginWindow`.
2. `AuthService` retrieves the corresponding user through `UserRepository`.
3. bcrypt verifies the entered password against the stored hash.
4. Successful authentication returns the corresponding `User` object.
5. `LoginWindow` emits `login_successful(user)`.
6. `main.py` opens `AccountWindow` for the authenticated user.
7. Invalid credentials produce an error handled by the interface.

### Account Deletion

1. The authenticated user opens the account-management interface.
2. The user enters their password and selects "Delete Account".
3. A confirmation dialog warns that deletion is permanent.
4. If the user confirms, `AccountWindow` calls `AuthService.delete_account()`.
5. `AuthService` retrieves the user and verifies the password using bcrypt.
6. `UserRepository` deletes the corresponding user record from SQLite.
7. Associated records are removed according to the database's cascading deletion constraints.
8. The interface displays a success message and emits `account_deleted`.
9. `main.py` returns the application to `LoginWindow`.

### User Logout

1. The authenticated user selects "Log Out" in `AccountWindow`.
2. The window emits `logout_requested`.
3. `main.py` closes the account-management window and returns to `LoginWindow`.
4. The user must authenticate again to access the account-management interface.


### Exception Handling

Expected errors are handled using Python `try`/`except` blocks.

Database constraint and SQLite errors are handled by the repository layer and converted into application-level exceptions when appropriate. The service layer validates user input and authentication. The PyQt6 interface catches these exceptions and displays user-friendly messages instead of allowing the application to terminate unexpectedly.