"""Exceptions exposed by the service layer."""


class ServiceError(RuntimeError):
    """Base class for errors raised at service boundaries."""


class MovieNotFoundError(ServiceError, LookupError):
    """The requested movie does not exist in the catalog."""


class InvalidRatingError(ServiceError, ValueError):
    """A rating is not supported by the application."""
