from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from ..client import TataCliqClient


def fetch_catalog_page(
    client: TataCliqClient,
    *,
    page: int = 1,
    page_size: Optional[int] = None,
) -> Tuple[List[Dict[str, Any]], dict]:
    """Fetch product catalog information from Tata CLiQ."""

    response = client.get_catalog(page=page, page_size=page_size)
    items = response.get("catalog") or response.get("items") or response.get("data") or []
    meta = response.get("pagination") or response.get("meta") or {}
    return items, meta
