 # Tata CLiQ Marketplace Integration

This repository contains a reference Python project that demonstrates how to build a robust marketplace integration between ERP systems and the Tata CLiQ seller ecosystem. The implementation borrows design inspiration from mature connectors such as Unicommerce and Increff, focusing on modularity, resilience, and clear separation between the transport, domain, and orchestration layers.

## Features

- OAuth 2.0 client-credential authentication with token caching.
- Typed domain models for orders, inventory positions, and fulfillment events.
- HTTP client with centralized retry, observability hooks, and structured exceptions.
- Service layer abstractions for synchronising orders and inventory with any ERP via adapter interfaces.
- Webhook utilities for validating signatures and ingesting Tata CLiQ push events.
- CLI helpers for ad-hoc troubleshooting and local workflows.
- Pytest-powered test scaffolding with requests-mock utilities.

## Project Layout

```
tata_cliq_integration/
  ├── pyproject.toml
  ├── README.md
  ├── tata_cliq_integration/
  │   ├── __init__.py
  │   ├── auth.py
  │   ├── client.py
  │   ├── config.py
  │   ├── exceptions.py
  │   ├── logging_utils.py
  │   ├── api/
  │   │   ├── __init__.py
  │   │   ├── catalog.py
  │   │   ├── inventory.py
  │   │   ├── orders.py
  │   │   └── shipments.py
  │   ├── models/
  │   │   ├── __init__.py
  │   │   ├── inventory.py
  │   │   └── orders.py
  │   ├── services/
  │   │   ├── __init__.py
  │   │   ├── erp_adapter.py
  │   │   ├── inventory_sync.py
  │   │   └── order_sync.py
  │   └── webhooks/
  │       ├── __init__.py
  │       ├── base.py
  │       └── order_status.py
  └── tests/
      ├── __init__.py
      ├── test_auth.py
      ├── test_client.py
      └── test_models.py
```

> **Note:** The HTTP paths used in the sample client mirror the publicly available Tata CLiQ Seller API documentation as of November 2025. Adjust the endpoints or payload shape to match your partnership contract.

## Quick Start

1. **Install dependencies**

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -e ".[dev]"
   ```

2. **Configure credentials**

   Export the required environment variables or create a `.env` file that is loaded into your process:

   ```bash
   export TATA_CLIQ_CLIENT_ID=your-app-id
   export TATA_CLIQ_CLIENT_SECRET=your-secret
   export TATA_CLIQ_SELLER_ID=your-seller-id
   export TATA_CLIQ_WAREHOUSE_ID=default-warehouse
   export TATA_CLIQ_WEBHOOK_SECRET=your-shared-secret
   ```

3. **Run the CLI**

   ```bash
   python -m tata_cliq_integration.cli orders pull --window-hours 4
   ```

   Replace `orders pull` with other commands such as `inventory push` to interact with the service layer.

## Extending for Your ERP

Implement the `ERPAdapter` protocol (defined in `services/erp_adapter.py`) to translate Tata CLiQ payloads into your ERP's data model. The adapter exposes composable hooks:

- `upsert_order`
- `acknowledge_order`
- `create_shipment`
- `update_inventory`

Plug your adapter into the service layer:

```python
from tata_cliq_integration.client import TataCliqClient
from tata_cliq_integration.config import TataCliqConfig
from tata_cliq_integration.services.order_sync import OrderSyncService
from my_project.erp import MyERPAdapter

config = TataCliqConfig.from_env()
client = TataCliqClient.from_config(config)
service = OrderSyncService(client=client, erp_adapter=MyERPAdapter())

service.pull_orders(window_hours=2)
```

## Webhook Handling

Use the helpers in `webhooks` to verify and process Tata CLiQ webhook callbacks:

```python
from tata_cliq_integration.config import TataCliqConfig
from tata_cliq_integration.webhooks.order_status import OrderStatusWebhook

config = TataCliqConfig.from_env()
handler = OrderStatusWebhook(config=config)

event = handler.parse(body, headers)
handler.dispatch(event)
```

The default dispatcher prints events to stdout. Override `handle_order_status_change` to integrate with your ERP.

## Testing

```bash
pytest
```

The sample tests mock HTTP responses using `requests-mock` to guarantee deterministic behaviour.

## License

MIT © Frappe Community Contributors
