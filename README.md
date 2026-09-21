# Movie Recommendation System

A desktop application that provides personalized movie recommendations based on user ratings, preferences, and movie metadata.

## Team

- Gabriela Feliz Villarubia (Y00629383) — User Management, Authentication, Testing
- Guillermo L. Rivera Matos (Y00632412) — Movie Catalog, Recommendation Engine, Repository Setup
- Pablo A. Rodríguez Ramos (Y00632424) — Requirements, Rating System, Watchlist

## Tech Stack

- Python
- PyQt6
- SQLite
- pandas
- Pillow
- MovieLens Dataset
- TMDB API
- GitLab CI

## Setup

### Prerequisites

- Python 3
- Git

### Installation

Clone the repository and enter the project directory:

```bash
git clone <repository-url>
cd coen3410-project
```

Install the required Python dependencies:

```bash
python -m pip install -r requirements.txt
```

The required packages are listed in `requirements.txt`.

## Running the Application

Run the application from the project root directory:

```bash
python -m src.main
```

The application currently opens to the login interface. New users can navigate to the registration interface to create an account and then return to the login screen.

## Testing

Automated tests are implemented using pytest.

Run the complete test suite from the project root directory:

```bash
python -m pytest
```

The current authentication tests verify functionality including:

- SQLite database and user table creation
- User creation and retrieval
- User registration
- Duplicate username rejection
- Username and password validation
- Successful login
- Incorrect password rejection
- Unknown user rejection

## Project Structure

```text
coen3410-project/
├── docs/
│   ├── architecture.md
│   ├── requirements.md
│   └── test-plan.md
├── src/
│   ├── database/
│   │   └── user_repository.py
│   ├── models/
│   │   └── user.py
│   ├── services/
│   │   └── auth_service.py
│   ├── ui/
│   │   ├── login_window.py
│   │   └── register_window.py
│   └── main.py
├── tests/
│   ├── test_auth_service.py
│   └── test_user_repository.py
├── .gitignore
├── .gitlab-ci.yml
├── README.md
└── requirements.txt
```

## Current Implementation Status

The project is under active development.

Currently implemented functionality includes user registration and login, password hashing and salting, SQLite user persistence, authentication validation, exception handling, and PyQt6 navigation between the login and registration interfaces.

Movie catalog, rating, watchlist, and recommendation functionality will be integrated as development continues.