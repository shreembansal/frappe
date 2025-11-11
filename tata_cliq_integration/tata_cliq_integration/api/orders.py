from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Iterable, List, Optional, Tuple

from ..client import TataCliqClient
from ..models import Order, parse_orders


def fetch_orders(
    client: TataCliqClient,
    *,
    status: Optional[str] = None,
    window_hours: Optional[int] = None,
    page_size: Optional[int] = None,
    max_pages: Optional[int] = None,
) -> Tuple[List[Order], dict]:
    """Pull order pages and convert them into domain models."""

    orders: List[Order] = []
    page = 1
    meta: dict = {}

    while True:
        response = client.get_orders(
            status=status,
            window_hours=window_hours,
            page=page,
            page_size=page_size,
        )
        orders.extend(parse_orders(response))
        meta = response.get("pagination") or response.get("meta") or {}

        has_more = bool(meta.get("has_more") or meta.get("next_page"))
        page += 1

        if (max_pages and page > max_pages) or not has_more:
            break

    return orders, meta


def acknowledge_new_orders(client: TataCliqClient, orders: Iterable[Order]) -> dict:
    """Send acknowledgement for a batch of orders."""
    order_ids = [order.order_id for order in orders]
    if not order_ids:
        return {"acknowledged": []}
    return client.acknowledge_orders(order_ids)


def compute_window(hours: Optional[int], *, fallback: int) -> int:
    return hours if hours is not None else fallback


def default_created_after(hours: int) -> str:
    threshold = datetime.now(timezone.utc) - timedelta(hours=hours)
    return threshold.isoformat()
