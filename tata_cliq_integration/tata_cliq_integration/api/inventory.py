from __future__ import annotations

from typing import Iterable, List, Optional, Tuple

from ..client import TataCliqClient
from ..models import InventoryPosition


def fetch_inventory_page(
    client: TataCliqClient,
    *,
    page: int = 1,
    page_size: Optional[int] = None,
) -> Tuple[List[InventoryPosition], dict]:
    """Fetch a single page of inventory positions."""

    response = client.get_inventory(page=page, page_size=page_size)
    inventory = [
        InventoryPosition.from_payload(item, default_warehouse=client.config.warehouse_id)
        for item in response.get("inventory", response.get("data", []))
    ]
    meta = response.get("pagination") or response.get("meta") or {}
    return inventory, meta


def push_inventory_updates(
    client: TataCliqClient,
    positions: Iterable[InventoryPosition],
) -> dict:
    """Publish inventory updates to Tata CLiQ."""

    updates = [position.to_update_payload() for position in positions]
    if not updates:
        return {"updated": []}
    return client.update_inventory(updates)
