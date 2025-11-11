from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, Optional


@dataclass(slots=True)
class InventoryPosition:
    sku: str
    warehouse_id: str
    available: int
    reserved: int
    updated_at: datetime
    raw: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_payload(cls, payload: dict, default_warehouse: Optional[str] = None) -> "InventoryPosition":
        timestamp = payload.get("updated_at") or payload.get("last_update_time")
        updated_at = (
            datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
            if timestamp
            else datetime.now(timezone.utc)
        )
        return cls(
            sku=payload.get("sku") or payload.get("seller_sku") or "",
            warehouse_id=payload.get("warehouse_id") or default_warehouse or "",
            available=int(payload.get("available", payload.get("qty", 0))),
            reserved=int(payload.get("reserved", 0)),
            updated_at=updated_at if updated_at.tzinfo else updated_at.replace(tzinfo=timezone.utc),
            raw=payload,
        )

    def to_update_payload(self) -> dict[str, Any]:
        return {
            "sku": self.sku,
            "available": self.available,
            "reserved": self.reserved,
            "warehouse_id": self.warehouse_id,
            "updated_at": self.updated_at.isoformat(),
        }
