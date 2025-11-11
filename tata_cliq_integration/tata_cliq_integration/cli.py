from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Iterable, List

from .config import TataCliqConfig
from .logging_utils import configure_default_logging
from .models import InventoryPosition
from .services import InventorySyncService, NullERPAdapter, OrderSyncService
from .client import TataCliqClient


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Tata CLiQ integration command line interface.")
    parser.add_argument("--log-level", default="INFO", help="Python logging level (default: INFO).")

    subparsers = parser.add_subparsers(dest="command")

    orders_parser = subparsers.add_parser("orders", help="Order synchronisation commands.")
    orders_sub = orders_parser.add_subparsers(dest="orders_command")

    orders_pull = orders_sub.add_parser("pull", help="Fetch orders from Tata CLiQ.")
    orders_pull.add_argument("--status", help="Filter by order status.")
    orders_pull.add_argument("--window-hours", type=int, help="Lookback window in hours.")
    orders_pull.add_argument("--page-size", type=int, help="Page size for API pagination.")
    orders_pull.add_argument("--max-pages", type=int, help="Maximum number of pages to fetch.")
    orders_pull.add_argument("--no-ack", action="store_true", help="Skip auto acknowledgement.")

    inventory_parser = subparsers.add_parser("inventory", help="Inventory related commands.")
    inventory_sub = inventory_parser.add_subparsers(dest="inventory_command")

    inventory_pull = inventory_sub.add_parser("pull", help="Fetch inventory snapshot.")
    inventory_pull.add_argument("--page-size", type=int, help="Page size.")
    inventory_pull.add_argument("--max-pages", type=int, help="Max pages.")

    inventory_push = inventory_sub.add_parser("push", help="Send inventory updates from JSON file.")
    inventory_push.add_argument("file", type=Path, help="Path to JSON file containing inventory data.")
    inventory_push.add_argument("--batch-size", type=int, help="Override batch size.", default=50)

    return parser


def load_inventory_from_file(path: Path) -> Iterable[InventoryPosition]:
    data = json.loads(path.read_text())
    if not isinstance(data, list):
        raise ValueError("Inventory JSON must be a list of objects.")
    for item in data:
        yield InventoryPosition.from_payload(item)


def run_orders_pull(args: argparse.Namespace, config: TataCliqConfig) -> int:
    client = TataCliqClient.from_config(config)
    service = OrderSyncService(
        client=client,
        erp_adapter=NullERPAdapter(),
        auto_acknowledge=not args.no_ack,
    )
    result = service.pull_and_acknowledge(
        status=args.status,
        window_hours=args.window_hours,
        page_size=args.page_size,
        max_pages=args.max_pages,
    )
    print(json.dumps({
        "orders": [order.to_dict() for order in result.orders],
        "meta": result.meta,
        "acknowledgement": result.acknowledgement,
    }, indent=2))
    return 0


def run_inventory_pull(args: argparse.Namespace, config: TataCliqConfig) -> int:
    client = TataCliqClient.from_config(config)
    service = InventorySyncService(
        client=client,
        erp_adapter=NullERPAdapter(),
        batch_size=args.page_size or 50,
    )
    inventory = service.pull_inventory(page_size=args.page_size, max_pages=args.max_pages)
    print(json.dumps([item.to_update_payload() for item in inventory], indent=2))
    return 0


def run_inventory_push(args: argparse.Namespace, config: TataCliqConfig) -> int:
    client = TataCliqClient.from_config(config)
    service = InventorySyncService(
        client=client,
        erp_adapter=NullERPAdapter(),
        batch_size=args.batch_size,
    )
    positions = list(load_inventory_from_file(args.file))
    response = service.push_inventory(positions)
    print(json.dumps(response, indent=2))
    return 0


def main(argv: List[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.command:
        parser.print_help()
        return 1

    log_level = getattr(logging, (args.log_level or "INFO").upper(), logging.INFO)
    configure_default_logging(level=log_level)
    config = TataCliqConfig.from_env()

    if args.command == "orders" and args.orders_command == "pull":
        return run_orders_pull(args, config)
    if args.command == "inventory" and args.inventory_command == "pull":
        return run_inventory_pull(args, config)
    if args.command == "inventory" and args.inventory_command == "push":
        return run_inventory_push(args, config)

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
