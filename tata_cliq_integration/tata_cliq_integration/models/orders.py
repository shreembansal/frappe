from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, Iterable, List, Optional


class OrderStatus(str, Enum):
    CREATED = "CREATED"
    APPROVED = "APPROVED"
    PACKED = "PACKED"
    DISPATCHED = "DISPATCHED"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"
    RETURNED = "RETURNED"
    UNKNOWN = "UNKNOWN"

    @classmethod
    def from_value(cls, value: Optional[str]) -> "OrderStatus":
        if not value:
            return cls.UNKNOWN
        try:
            return cls(value.upper())
        except ValueError:
            return cls.UNKNOWN


@dataclass(slots=True)
class OrderItem:
    sku: str
    quantity: int
    selling_price: Decimal
    mrp: Decimal
    discount: Decimal = Decimal("0.0")
    tax: Decimal = Decimal("0.0")
    status: OrderStatus = OrderStatus.UNKNOWN
    raw: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_payload(cls, payload: dict) -> "OrderItem":
        return cls(
            sku=payload.get("sku") or payload.get("seller_sku") or "",
            quantity=int(payload.get("quantity", 0)),
            selling_price=Decimal(str(payload.get("selling_price", "0"))),
            mrp=Decimal(str(payload.get("mrp", "0"))),
            discount=Decimal(str(payload.get("discount", "0"))),
            tax=Decimal(str(payload.get("tax", "0"))),
            status=OrderStatus.from_value(payload.get("status")),
            raw=payload,
        )


@dataclass(slots=True)
class Address:
    name: str
    line1: str
    line2: Optional[str]
    city: str
    state: str
    postal_code: str
    country: str
    phone: Optional[str] = None
    email: Optional[str] = None
    raw: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_payload(cls, payload: Optional[dict]) -> Optional["Address"]:
        if not payload:
            return None
        return cls(
            name=payload.get("name") or "",
            line1=payload.get("address_line1") or "",
            line2=payload.get("address_line2"),
            city=payload.get("city") or "",
            state=payload.get("state") or "",
            postal_code=payload.get("postal_code") or payload.get("pincode") or "",
            country=payload.get("country") or "IN",
            phone=payload.get("phone"),
            email=payload.get("email"),
            raw=payload,
        )


@dataclass(slots=True)
class PaymentInfo:
    method: str
    amount: Decimal
    currency: str = "INR"
    status: Optional[str] = None
    collected_at: Optional[datetime] = None
    raw: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_payload(cls, payload: Optional[dict]) -> Optional["PaymentInfo"]:
        if not payload:
            return None
        timestamp = payload.get("collected_at")
        collected_at = datetime.fromisoformat(timestamp) if timestamp else None
        return cls(
            method=payload.get("method") or "UNKNOWN",
            amount=Decimal(str(payload.get("amount", "0"))),
            currency=payload.get("currency") or "INR",
            status=payload.get("status"),
            collected_at=collected_at,
            raw=payload,
        )


@dataclass(slots=True)
class Order:
    order_id: str
    status: OrderStatus
    placed_at: datetime
    updated_at: Optional[datetime]
    buyer: Optional[Address]
    shipping_address: Optional[Address]
    billing_address: Optional[Address]
    items: List[OrderItem]
    payment: Optional[PaymentInfo]
    total: Decimal
    currency: str
    channel: Optional[str] = None
    fulfilment_type: Optional[str] = None
    raw: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_payload(cls, payload: dict) -> "Order":
        placed_at = cls._parse_datetime(payload.get("order_date") or payload.get("created_at"))
        updated_at = cls._parse_datetime(payload.get("updated_at"))
        items = [OrderItem.from_payload(item) for item in payload.get("items", [])]
        total = Decimal(str(payload.get("total_amount", payload.get("grand_total", "0"))))
        currency = payload.get("currency") or "INR"
        return cls(
            order_id=payload.get("order_id") or payload.get("id") or "",
            status=OrderStatus.from_value(payload.get("status")),
            placed_at=placed_at,
            updated_at=updated_at,
            buyer=Address.from_payload(payload.get("buyer")),
            shipping_address=Address.from_payload(payload.get("shipping_address")),
            billing_address=Address.from_payload(payload.get("billing_address")),
            items=items,
            payment=PaymentInfo.from_payload(payload.get("payment")),
            total=total,
            currency=currency,
            channel=payload.get("channel"),
            fulfilment_type=payload.get("fulfilment_type"),
            raw=payload,
        )

    @staticmethod
    def _parse_datetime(value: Optional[str]) -> datetime:
        if value:
            try:
                dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
                return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
            except ValueError:
                pass
        return datetime.now(timezone.utc)

    def to_dict(self) -> Dict[str, Any]:
        """Return a serialisable dictionary representation."""
        return {
            "order_id": self.order_id,
            "status": self.status.value,
            "placed_at": self.placed_at.isoformat(),
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "total": str(self.total),
            "currency": self.currency,
            "channel": self.channel,
            "fulfilment_type": self.fulfilment_type,
            "items": [item.raw for item in self.items],
            "buyer": self.buyer.raw if self.buyer else None,
            "shipping_address": self.shipping_address.raw if self.shipping_address else None,
            "billing_address": self.billing_address.raw if self.billing_address else None,
            "payment": self.payment.raw if self.payment else None,
        }


def parse_orders(payload: dict) -> list[Order]:
    orders_data: Iterable[dict] = payload.get("orders") or payload.get("data") or []
    return [Order.from_payload(order) for order in orders_data]
