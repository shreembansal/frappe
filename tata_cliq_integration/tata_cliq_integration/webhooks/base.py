from __future__ import annotations

import hmac
import json
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from typing import Mapping, Optional

from ..config import TataCliqConfig
from ..exceptions import ConfigurationError
from ..logging_utils import get_logger


@dataclass(slots=True)
class WebhookEvent:
    event_type: str
    payload: dict
    received_at: datetime
    headers: Mapping[str, str]


class WebhookHandler:
    """Base class for Tata CLiQ webhook handlers."""

    signature_header = "X-TC-Signature"
    timestamp_header = "X-TC-Timestamp"

    def __init__(
        self,
        *,
        config: TataCliqConfig,
        logger: Optional[logging.Logger] = None,
    ) -> None:
        if not config.webhook_secret:
            raise ConfigurationError("Webhook secret is required to validate Tata CLiQ callbacks.")
        self.config = config
        self.logger = logger or get_logger(__name__)

    def parse(self, body: bytes | str, headers: Mapping[str, str]) -> WebhookEvent:
        payload = self._parse_payload(body)
        self._verify_signature(body, headers)
        event_type = payload.get("event") or payload.get("type") or "unknown"
        event = WebhookEvent(
            event_type=event_type,
            payload=payload,
            received_at=datetime.now(timezone.utc),
            headers=headers,
        )
        return event

    def dispatch(self, event: WebhookEvent) -> None:
        self.logger.info("Dispatching Tata CLiQ webhook", extra={"event_type": event.event_type})
        self.handle(event)

    def handle(self, event: WebhookEvent) -> None:  # pragma: no cover - meant to be overridden
        raise NotImplementedError("Subclasses must implement handle().")

    def _parse_payload(self, body: bytes | str) -> dict:
        if isinstance(body, bytes):
            body = body.decode("utf-8")
        try:
            return json.loads(body or "{}")
        except json.JSONDecodeError as exc:
            self.logger.exception("Failed to decode webhook payload")
            raise ValueError("Invalid JSON payload") from exc

    def _verify_signature(self, body: bytes | str, headers: Mapping[str, str]) -> None:
        signature = headers.get(self.signature_header)
        timestamp = headers.get(self.timestamp_header)
        if not signature or not timestamp:
            raise ValueError("Missing webhook signature headers")

        if isinstance(body, str):
            body_bytes = body.encode("utf-8")
        else:
            body_bytes = body

        signed_payload = f"{timestamp}.{body_bytes.decode('utf-8')}".encode("utf-8")
        expected = hmac.new(
            key=self.config.webhook_secret.encode("utf-8"),
            msg=signed_payload,
            digestmod=sha256,
        ).hexdigest()

        if not hmac.compare_digest(expected, signature):
            raise ValueError("Invalid webhook signature")
