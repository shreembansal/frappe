"""Domain-oriented helpers built on top of the raw client."""

from .catalog import fetch_catalog_page
from .inventory import fetch_inventory_page, push_inventory_updates
from .orders import acknowledge_new_orders, fetch_orders
from .shipments import push_shipment_update

__all__ = [
    "acknowledge_new_orders",
    "fetch_orders",
    "fetch_catalog_page",
    "fetch_inventory_page",
    "push_inventory_updates",
    "push_shipment_update",
]
