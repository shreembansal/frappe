from __future__ import annotations

from typing import Optional

from .base import WebhookEvent, WebhookHandler


class OrderStatusWebhook(WebhookHandler):
    """Processes order status change events."""

    def handle(self, event: WebhookEvent) -> None:
        payload = event.payload
        order_id = payload.get("order_id") or payload.get("id")
        status = payload.get("status") or payload.get("order_status")
        self.logger.info(
            "Received Tata CLiQ order status update",
            extra={"order_id": order_id, "status": status},
        )
        self.handle_order_status_change(order_id, status, payload, event)

    def handle_order_status_change(
        self,
        order_id: Optional[str],
        status: Optional[str],
        payload: dict,
        event: WebhookEvent,
    ) -> None:  # pragma: no cover - provide hook for implementers
        self.logger.debug(
            "Unhandled order status change; override handle_order_status_change to add behaviour",
            extra={"order_id": order_id, "status": status},
        )
