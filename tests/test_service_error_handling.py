import pytest

from src.database.errors import DatabaseError, InvalidDataError, RecordNotFoundError
from src.services.error_handling import translate_database_errors
from src.services.errors import InvalidRatingError, MovieNotFoundError, ServiceError


def test_database_error_defaults_to_service_error_with_message_and_cause():
    database_error = DatabaseError("database unavailable")

    with pytest.raises(ServiceError, match="database unavailable") as raised:
        with translate_database_errors():
            raise database_error

    assert raised.value.__cause__ is database_error


@pytest.mark.parametrize(
    ("database_error", "service_error"),
    [
        (RecordNotFoundError("missing movie"), MovieNotFoundError),
        (InvalidDataError("invalid rating"), InvalidRatingError),
    ],
)
def test_selected_database_errors_use_specific_translation(database_error, service_error):
    with pytest.raises(service_error, match=str(database_error)) as raised:
        with translate_database_errors(
            {
                RecordNotFoundError: MovieNotFoundError,
                InvalidDataError: InvalidRatingError,
            }
        ):
            raise database_error

    assert raised.value.__cause__ is database_error


def test_unrelated_error_propagates_unchanged():
    error = TypeError("programming error")

    with pytest.raises(TypeError) as raised:
        with translate_database_errors():
            raise error

    assert raised.value is error
