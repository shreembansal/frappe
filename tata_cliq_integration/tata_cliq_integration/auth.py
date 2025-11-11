from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass
from typing import Optional

import requests

from .config import TataCliqConfig
from .exceptions import AuthenticationError, RateLimitExceeded

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class AccessToken:
    token: str
    expires_at: float
    token_type: str = "Bearer"
    scope: Optional[str] = None

    @classmethod
    def from_response(cls, payload: dict, *, skew: int = 30) -> "AccessToken":
        try:
            access_token = payload["access_token"]
            expires_in = int(payload.get("expires_in", 3600))
            token_type = payload.get("token_type", "Bearer")
            scope = payload.get("scope")
        except (KeyError, ValueError, TypeError) as exc:  # pragma: no cover - defensive
            raise AuthenticationError("Malformed authentication response from Tata CLiQ") from exc

        expires_at = time.time() + max(expires_in - skew, 0)
        return cls(token=access_token, expires_at=expires_at, token_type=token_type, scope=scope)

    def is_expired(self) -> bool:
        return time.time() >= self.expires_at


class TokenManager:
    """Manages OAuth token lifecycle for Tata CLiQ API."""

    def __init__(
        self,
        config: TataCliqConfig,
        *,
        session: Optional[requests.Session] = None,
        logger_: Optional[logging.Logger] = None,
    ) -> None:
        self.config = config
        self.session = session or requests.Session()
        self.logger = logger_ or logger
        self._lock = threading.RLock()
        self._token: Optional[AccessToken] = None

    def get_token(self, *, force_refresh: bool = False) -> AccessToken:
        with self._lock:
            if not force_refresh and self._token and not self._token.is_expired():
                return self._token
            self.logger.debug("Refreshing Tata CLiQ access token", extra={"force_refresh": force_refresh})
            token = self._request_token()
            self._token = token
            return token

    def get_authorization_header(self) -> dict[str, str]:
        token = self.get_token()
        return {"Authorization": f"{token.token_type} {token.token}"}

    def clear_token(self) -> None:
        with self._lock:
            self._token = None

    def _request_token(self) -> AccessToken:
        payload = {
            "grant_type": "client_credentials",
            "client_id": self.config.client_id,
            "client_secret": self.config.client_secret,
            "scope": self.config.token_scope,
        }
        response = self.session.post(self.config.auth_url, data=payload, timeout=self.config.request_timeout)

        if response.status_code == requests.codes.too_many_requests:
            raise RateLimitExceeded("Token endpoint responded with 429 Too Many Requests")

        if not response.ok:
            self.logger.error(
                "Failed to obtain Tata CLiQ access token",
                extra={"status_code": response.status_code, "response": response.text},
            )
            raise AuthenticationError(
                f"Unable to obtain access token (HTTP {response.status_code})",
                code=str(response.status_code),
            )

        data = response.json()
        token = AccessToken.from_response(data)
        self.logger.debug("Successfully obtained Tata CLiQ access token", extra={"expires_at": token.expires_at})
        return token
