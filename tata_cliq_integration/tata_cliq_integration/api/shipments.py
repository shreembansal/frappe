from __future__ import annotations

from typing import Any, Dict, List, Optional

from ..client import TataCliqClient


def push_shipment_update(
    client: TataCliqClient,
    *,
    order_id: str,
    awb_number: str,
    courier_code: str,
    dispatched_at: Optional[str] = None,
    expected_delivery_at: Optional[str] = None,
    items: Optional[List[Dict[str, Any]]] = None,
) -> dict:
    """Submit shipment tracking details to Tata CLiQ."""

    return client.update_shipment(
        order_id,
        awb_number=awb_number,
        courier_code=courier_code,
        dispatched_at=dispatched_at,
        expected_delivery_at=expected_delivery_at,
        items=items,
    )
