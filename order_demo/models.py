"""The data that travels through an order."""

from dataclasses import dataclass


@dataclass
class Order:
    order_number: str
    customer_email: str
    items: list[str]
    total_dollars: int
