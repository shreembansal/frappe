from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Iterable, Optional

from ..api.orders import acknowledge_new_orders, fetch_orders
from ..client import TataCliqClient
from ..models import Order
from ..logging_utils import get_logger
from .erp_adapter import ERPAdapter


@dataclass
class OrderSyncResult:
    orders: list[Order]
    meta: dict
    acknowledgement: Optional[dict] = None


class OrderSyncService:
    """Coordinates order synchronisation between Tata CLiQ and the host ERP."""

    def __init__(
        self,
        *,
        client: TataCliqClient,
        erp_adapter: ERPAdapter,
        auto_acknowledge: bool = True,
        logger: Optional[logging.Logger] = None,
    ) -> None:
        self.client = client
        self.erp_adapter = erp_adapter
        self.auto_acknowledge = auto_acknowledge
        self.logger = logger or get_logger(__name__)

    def pull_orders(
        self,
        *,
        status: Optional[str] = None,
        window_hours: Optional[int] = None,
        page_size: Optional[int] = None,
        max_pages: Optional[int] = None,
    ) -> OrderSyncResult:
        orders, meta = fetch_orders(
            self.client,
            status=status,
            window_hours=window_hours or self.client.config.default_order_window_hours,
            page_size=page_size,
            max_pages=max_pages,
        )

        for order in orders:
            self.logger.debug("Upserting Tata CLiQ order", extra={"order_id": order.order_id})
            self.erp_adapter.upsert_order(order)

        return OrderSyncResult(orders=orders, meta=meta)

    def pull_and_acknowledge(
        self,
        *,
        status: Optional[str] = None,
        window_hours: Optional[int] = None,
        page_size: Optional[int] = None,
        max_pages: Optional[int] = None,
    ) -> OrderSyncResult:
        result = self.pull_orders(
            status=status,
            window_hours=window_hours,
            page_size=page_size,
            max_pages=max_pages,
        )

        if self.auto_acknowledge and result.orders:
            ack_response = acknowledge_new_orders(self.client, result.orders)
            for order in result.orders:
                self.erp_adapter.acknowledge_order(order, ack_response)
            result.acknowledgement = ack_response

        return result

    def acknowledge_only(self, orders: Iterable[Order]) -> dict:
        response = acknowledge_new_orders(self.client, orders)
        for order in orders:
            self.erp_adapter.acknowledge_order(order, response)
        return response
