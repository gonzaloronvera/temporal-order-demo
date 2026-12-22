"""The data that travels through an order."""

from dataclasses import dataclass


@dataclass
class Item:
    product: str
    quantity: int
    unit_price_cents: int  # Money is kept in cents to avoid rounding errors


@dataclass
class Order:
    order_number: str
    customer_email: str
    items: list[Item]

    @property
    def total_cents(self) -> int:
        return sum(item.quantity * item.unit_price_cents for item in self.items)


def format_money(cents: int) -> str:
    return f"${cents / 100:.2f}"
