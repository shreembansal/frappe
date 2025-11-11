from __future__ import annotations

from typing import Protocol

from ..models import InventoryPosition, Order


class ERPAdapter(Protocol):
    """Contract that must be fulfilled by host ERP implementations."""

    def upsert_order(self, order: Order) -> None:
        ...

    def acknowledge_order(self, order: Order, response: dict) -> None:
        ...

    def create_shipment(self, order: Order, response: dict) -> None:
        ...

    def update_inventory(self, position: InventoryPosition, response: dict) -> None:
        ...


class NullERPAdapter:
    """No-op adapter useful for testing or CLI exploration."""

    def upsert_order(self, order: Order) -> None:  # pragma: no cover - simple no-op
        pass

    def acknowledge_order(self, order: Order, response: dict) -> None:  # pragma: no cover - simple no-op
        pass

    def create_shipment(self, order: Order, response: dict) -> None:  # pragma: no cover - simple no-op
        pass

    def update_inventory(self, position: InventoryPosition, response: dict) -> None:  # pragma: no cover
        pass
