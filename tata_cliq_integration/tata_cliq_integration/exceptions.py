from __future__ import annotations

from http import HTTPStatus
from typing import Optional


class TataCliqError(Exception):
    """Base exception for all Tata CLiQ integration errors."""

    def __init__(self, message: str, *, code: Optional[str] = None) -> None:
        super().__init__(message)
        self.code = code


class ConfigurationError(TataCliqError):
    """Raised when mandatory configuration is missing or invalid."""


class AuthenticationError(TataCliqError):
    """Raised when authentication against Tata CLiQ fails."""


class AuthorizationError(TataCliqError):
    """Raised when the integration does not have rights to perform an action."""


class RateLimitExceeded(TataCliqError):
    """Raised when the API responds with a throttling error."""


class APIError(TataCliqError):
    """Raised for non-success HTTP responses from Tata CLiQ."""

    def __init__(
        self,
        message: str,
        *,
        status_code: Optional[int] = None,
        code: Optional[str] = None,
        payload: Optional[dict] = None,
    ) -> None:
        super().__init__(message, code=code)
        self.status_code = status_code
        self.payload = payload or {}

    @property
    def is_client_error(self) -> bool:
        return bool(self.status_code and 400 <= self.status_code < 500)

    @property
    def is_server_error(self) -> bool:
        return bool(self.status_code and self.status_code >= HTTPStatus.INTERNAL_SERVER_ERROR)
