from __future__ import annotations

import logging
from typing import Iterable, List, Optional

from ..api.inventory import fetch_inventory_page, push_inventory_updates
from ..client import TataCliqClient
from ..logging_utils import get_logger
from ..models import InventoryPosition
from .erp_adapter import ERPAdapter


class InventorySyncService:
    """Handles bi-directional inventory synchronisation."""

    def __init__(
        self,
        *,
        client: TataCliqClient,
        erp_adapter: ERPAdapter,
        batch_size: int = 50,
        logger: Optional[logging.Logger] = None,
    ) -> None:
        self.client = client
        self.erp_adapter = erp_adapter
        self.batch_size = batch_size
        self.logger = logger or get_logger(__name__)

    def pull_inventory(self, *, page_size: Optional[int] = None, max_pages: Optional[int] = None) -> List[InventoryPosition]:
        page = 1
        results: List[InventoryPosition] = []
        while True:
            inventory, meta = fetch_inventory_page(
                self.client,
                page=page,
                page_size=page_size or self.batch_size,
            )
            for position in inventory:
                self.erp_adapter.update_inventory(position, response={"source": "pull"})
            results.extend(inventory)

            has_more = bool(meta.get("has_more") or meta.get("next_page"))
            page += 1
            if (max_pages and page > max_pages) or not has_more:
                break
        return results

    def push_inventory(self, positions: Iterable[InventoryPosition]) -> dict:
        batched: List[InventoryPosition] = []
        aggregated_response: dict = {"batches": []}

        def flush_batch(batch: List[InventoryPosition]) -> None:
            if not batch:
                return
            response = push_inventory_updates(self.client, batch)
            aggregated_response["batches"].append(response)
            for position in batch:
                self.erp_adapter.update_inventory(position, response=response)

        for position in positions:
            batched.append(position)
            if len(batched) >= self.batch_size:
                flush_batch(batched)
                batched = []

        flush_batch(batched)
        return aggregated_response
