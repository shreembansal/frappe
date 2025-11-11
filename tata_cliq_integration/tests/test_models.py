from datetime import timezone
from decimal import Decimal

from tata_cliq_integration.models import InventoryPosition, OrderStatus, parse_orders


def sample_order_payload():
    return {
        "order_id": "123",
        "status": "CREATED",
        "order_date": "2025-01-01T10:00:00+00:00",
        "items": [
            {
                "sku": "SKU-1",
                "quantity": 2,
                "selling_price": "1000.00",
                "mrp": "1200.00",
            }
        ],
        "total_amount": "2000.00",
        "currency": "INR",
    }


def test_parse_orders():
    payload = {"orders": [sample_order_payload()]}
    orders = parse_orders(payload)
    assert len(orders) == 1
    order = orders[0]
    assert order.order_id == "123"
    assert order.status == OrderStatus.CREATED
    assert order.total == Decimal("2000.00")


def test_inventory_position_from_payload():
    payload = {
        "sku": "SKU-1",
        "available": 10,
        "reserved": 2,
        "updated_at": "2025-01-01T10:00:00+00:00",
    }
    position = InventoryPosition.from_payload(payload, default_warehouse="WH-1")
    assert position.warehouse_id == "WH-1"
    assert position.available == 10
    assert position.updated_at.tzinfo == timezone.utc
