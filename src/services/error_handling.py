
"""Shared translation of persistence exceptions at service boundaries."""

from collections.abc import Iterator, Mapping
from contextlib import contextmanager

from src.database.errors import DatabaseError
from src.services.errors import ServiceError


@contextmanager
def translate_database_errors(
    translations: Mapping[type[DatabaseError], type[ServiceError]] | None = None,
) -> Iterator[None]:
    """Translate selected database exceptions, then other database errors.

    Optional mappings are checked in insertion order.
    The first matching exception class determines the translation.
    All translated exceptions retain the original message and cause.
    Unrelated exceptions propagate unchanged.
    """
    try:
        yield
    except DatabaseError as error:
        for database_error, service_error in (translations or {}).items():
            if isinstance(error, database_error):
                raise service_error(str(error)) from error

        raise ServiceError(str(error)) from error
