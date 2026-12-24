"""Custom application exceptions mapped cleanly to HTTP responses."""

from typing import Any


class SocialPulseError(Exception):
    """Base domain exception."""

    status_code: int = 500
    error_code: str = "internal_error"

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        error_code: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code
        if error_code is not None:
            self.error_code = error_code
        self.details = details or {}


class AuthenticationError(SocialPulseError):
    status_code = 401
    error_code = "authentication_failed"


class AuthorizationError(SocialPulseError):
    status_code = 403
    error_code = "permission_denied"


class NotFoundError(SocialPulseError):
    status_code = 404
    error_code = "not_found"


class ConflictError(SocialPulseError):
    status_code = 409
    error_code = "conflict"


class ValidationError(SocialPulseError):
    status_code = 422
    error_code = "validation_error"


class RateLimitError(SocialPulseError):
    status_code = 429
    error_code = "rate_limit_exceeded"


class ExternalSourceError(SocialPulseError):
    status_code = 502
    error_code = "external_source_error"
