from __future__ import annotations

import logging
import time
from typing import Any, Callable, Dict, Iterable, Optional
from urllib.parse import urljoin

import requests

from .auth import TokenManager
from .config import TataCliqConfig
from .exceptions import APIError, AuthorizationError, RateLimitExceeded

ResponseHandler = Callable[[requests.Response], Any]

logger = logging.getLogger(__name__)

RETRYABLE_STATUS_CODES = {500, 502, 503, 504}


class TataCliqClient:
    """Thin HTTP client around the Tata CLiQ seller API."""

    def __init__(
        self,
        config: TataCliqConfig,
        *,
        session: Optional[requests.Session] = None,
        token_manager: Optional[TokenManager] = None,
        logger_: Optional[logging.Logger] = None,
    ) -> None:
        self.config = config
        self.session = session or requests.Session()
        self.token_manager = token_manager or TokenManager(config=config, session=self.session)
        self.logger = logger_ or logger

    @classmethod
    def from_config(cls, config: TataCliqConfig) -> "TataCliqClient":
        return cls(config=config)

    # ------------------------------------------------------------------ #
    # Low level HTTP helpers
    # ------------------------------------------------------------------ #

    def request(
        self,
        method: str,
        path: str,
        *,
        params: Optional[dict[str, Any]] = None,
        json: Optional[dict[str, Any]] = None,
        data: Optional[dict[str, Any]] = None,
        headers: Optional[dict[str, str]] = None,
        expected: Iterable[int] | int = (200, 201, 202),
        response_handler: Optional[ResponseHandler] = None,
    ) -> Any:
        url = urljoin(self.config.api_base_url.rstrip("/") + "/", path.lstrip("/"))
        expected_statuses = {expected} if isinstance(expected, int) else set(expected)
        attempt = 0
        backoff = self.config.retry_backoff_seconds

        while True:
            attempt += 1
            try:
                response = self._send(
                    method,
                    url,
                    params=params,
                    json=json,
                    data=data,
                    headers=headers,
                )
            except requests.RequestException as exc:
                if attempt > self.config.max_retries:
                    raise APIError(f"HTTP request failed after {attempt} attempts: {exc}") from exc
                self.logger.warning(
                    "Transient network error while calling Tata CLiQ",
                    extra={"attempt": attempt, "error": str(exc), "url": url},
                )
                time.sleep(backoff * attempt)
                continue

            if response.status_code in expected_statuses:
                if response_handler:
                    return response_handler(response)
                return self._parse_response(response)

            if response.status_code == requests.codes.too_many_requests:
                if attempt > self.config.max_retries:
                    raise RateLimitExceeded("Exceeded retry attempts after 429 Too Many Requests")
                self._sleep_for_retry(response, attempt)
                continue

            if response.status_code in RETRYABLE_STATUS_CODES and attempt <= self.config.max_retries:
                self.logger.warning(
                    "Retryable Tata CLiQ error",
                    extra={"status_code": response.status_code, "attempt": attempt, "url": url},
                )
                time.sleep(backoff * attempt)
                continue

            self._raise_api_error(response)

    def _send(
        self,
        method: str,
        url: str,
        *,
        params: Optional[dict[str, Any]],
        json: Optional[dict[str, Any]],
        data: Optional[dict[str, Any]],
        headers: Optional[dict[str, str]],
    ) -> requests.Response:
        default_headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": self.config.user_agent,
            "X-Seller-Id": self.config.seller_id,
        }
        default_headers.update(self.config.extra_headers)
        default_headers.update(self.token_manager.get_authorization_header())

        if headers:
            default_headers.update(headers)

        response = self.session.request(
            method.upper(),
            url,
            params=params,
            json=json,
            data=data,
            headers=default_headers,
            timeout=self.config.request_timeout,
        )

        if response.status_code == requests.codes.unauthorized:
            # Clear token and retry once with fresh credential.
            self.token_manager.clear_token()
            default_headers.update(self.token_manager.get_authorization_header())
            response = self.session.request(
                method.upper(),
                url,
                params=params,
                json=json,
                data=data,
                headers=default_headers,
                timeout=self.config.request_timeout,
            )

        return response

    @staticmethod
    def _sleep_for_retry(response: requests.Response, attempt: int) -> None:
        retry_after = response.headers.get("Retry-After")
        delay = float(retry_after) if retry_after else 1.0 * attempt
        time.sleep(delay)

    def _parse_response(self, response: requests.Response) -> Any:
        if response.content:
            try:
                return response.json()
            except ValueError:  # pragma: no cover - defensive
                return response.text
        return None

    def _raise_api_error(self, response: requests.Response) -> None:
        payload: Dict[str, Any]
        try:
            payload = response.json()
        except ValueError:
            payload = {"raw": response.text}

        message = payload.get("message") or payload.get("error") or "Unexpected Tata CLiQ API error"

        if response.status_code == requests.codes.forbidden:
            raise AuthorizationError(message, code=str(payload.get("code")), payload=payload)

        raise APIError(
            message,
            status_code=response.status_code,
            code=str(payload.get("code")),
            payload=payload,
        )

    # ------------------------------------------------------------------ #
    # High level API operations
    # ------------------------------------------------------------------ #

    def get_orders(
        self,
        *,
        status: Optional[str] = None,
        window_hours: Optional[int] = None,
        created_after: Optional[str] = None,
        created_before: Optional[str] = None,
        page: int = 1,
        page_size: Optional[int] = None,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {
            "page": page,
            "page_size": page_size or self.config.default_page_size,
        }
        if status:
            params["status"] = status
        if window_hours:
            params["window_hours"] = window_hours
        if created_after:
            params["created_after"] = created_after
        if created_before:
            params["created_before"] = created_before

        return self.request("GET", "/v1/orders", params=params)

    def get_order(self, order_id: str) -> dict[str, Any]:
        return self.request("GET", f"/v1/orders/{order_id}")

    def acknowledge_orders(self, order_ids: list[str]) -> dict[str, Any]:
        payload = {"orders": [{"order_id": oid} for oid in order_ids]}
        return self.request("POST", "/v1/orders/acknowledge", json=payload, expected=202)

    def cancel_order(self, order_id: str, *, reason: str, comment: Optional[str] = None) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "order_id": order_id,
            "reason": reason,
        }
        if comment:
            payload["comment"] = comment
        return self.request("POST", "/v1/orders/cancel", json=payload, expected=202)

    def update_shipment(
        self,
        order_id: str,
        *,
        awb_number: str,
        courier_code: str,
        dispatched_at: Optional[str] = None,
        expected_delivery_at: Optional[str] = None,
        items: Optional[list[dict[str, Any]]] = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "order_id": order_id,
            "awb_number": awb_number,
            "courier_code": courier_code,
        }
        if dispatched_at:
            payload["dispatched_at"] = dispatched_at
        if expected_delivery_at:
            payload["expected_delivery_at"] = expected_delivery_at
        if items:
            payload["items"] = items
        return self.request("POST", "/v1/shipments/update", json=payload, expected=202)

    def update_inventory(self, updates: list[dict[str, Any]]) -> dict[str, Any]:
        payload = {"inventory": updates, "warehouse_id": self.config.warehouse_id}
        return self.request("POST", "/v1/inventory/update", json=payload, expected=202)

    def get_inventory(self, *, page: int = 1, page_size: Optional[int] = None) -> dict[str, Any]:
        params = {
            "page": page,
            "page_size": page_size or self.config.default_page_size,
        }
        return self.request("GET", "/v1/inventory", params=params)

    def get_catalog(self, *, page: int = 1, page_size: Optional[int] = None) -> dict[str, Any]:
        params = {
            "page": page,
            "page_size": page_size or self.config.default_page_size,
        }
        return self.request("GET", "/v1/catalog", params=params)

    def register_webhook(self, callback_url: str, *, events: Optional[list[str]] = None) -> dict[str, Any]:
        payload = {
            "callback_url": callback_url,
            "events": events or ["order.created", "order.updated", "shipment.updated"],
        }
        return self.request("POST", "/v1/webhooks/register", json=payload, expected=201)
