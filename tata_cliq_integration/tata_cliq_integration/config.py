from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Mapping, Optional

from .exceptions import ConfigurationError


def _env(key: str, default: Optional[str] = None, *, env: Mapping[str, str]) -> Optional[str]:
    value = env.get(key, default)
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


DEFAULT_API_BASE_URL = "https://seller.api.tatacliq.com"
DEFAULT_AUTH_URL = "https://seller.api.tatacliq.com/oauth/token"


@dataclass(slots=True)
class TataCliqConfig:
    """Configuration container for Tata CLiQ marketplace integration."""

    client_id: str
    client_secret: str
    seller_id: str
    warehouse_id: Optional[str] = None
    channel_id: Optional[str] = None
    api_base_url: str = DEFAULT_API_BASE_URL
    auth_url: str = DEFAULT_AUTH_URL
    webhook_secret: Optional[str] = None
    request_timeout: int = 30
    max_retries: int = 3
    retry_backoff_seconds: float = 0.5
    user_agent: str = "tata-cliq-integration/0.1.0"
    default_order_window_hours: int = 4
    default_page_size: int = 50
    extra_headers: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        missing = [
            name
            for name in ("client_id", "client_secret", "seller_id")
            if not getattr(self, name)
        ]
        if missing:
            raise ConfigurationError(f"Missing required configuration values: {', '.join(missing)}")

    @property
    def token_scope(self) -> str:
        return f"seller:{self.seller_id}"

    @classmethod
    def from_env(cls, prefix: str = "TATA_CLIQ_", *, env: Optional[Mapping[str, str]] = None) -> "TataCliqConfig":
        """Create configuration from environment variables."""

        env = env or os.environ
        data = {
            "client_id": _env(f"{prefix}CLIENT_ID", env=env),
            "client_secret": _env(f"{prefix}CLIENT_SECRET", env=env),
            "seller_id": _env(f"{prefix}SELLER_ID", env=env),
            "warehouse_id": _env(f"{prefix}WAREHOUSE_ID", env=env),
            "channel_id": _env(f"{prefix}CHANNEL_ID", env=env),
            "api_base_url": _env(f"{prefix}API_BASE_URL", env=env) or DEFAULT_API_BASE_URL,
            "auth_url": _env(f"{prefix}AUTH_URL", env=env) or DEFAULT_AUTH_URL,
            "webhook_secret": _env(f"{prefix}WEBHOOK_SECRET", env=env),
        }

        timeout = _env(f"{prefix}REQUEST_TIMEOUT", env=env)
        retries = _env(f"{prefix}MAX_RETRIES", env=env)
        backoff = _env(f"{prefix}RETRY_BACKOFF_SECONDS", env=env)

        if timeout:
            data["request_timeout"] = int(timeout)
        if retries:
            data["max_retries"] = int(retries)
        if backoff:
            data["retry_backoff_seconds"] = float(backoff)

        return cls(**data)  # type: ignore[arg-type]
