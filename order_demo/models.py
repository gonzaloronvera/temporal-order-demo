"""The data that travels through an order."""

import random
from dataclasses import dataclass

# Problems the person giving the demo can simulate.
PROBLEMS = [
    "out of stock",
    "card declined",
    "cannot be shipped",
    "payment service down",
]


@dataclass
class Order:
    order_number: str
    customer_email: str
    items: list[str]
    total_dollars: int
    problem_to_simulate: str | None = None  # One of PROBLEMS, or None for no problem


def sample_order(problem: str | None = None) -> Order:
    """The same small order every time, with a new order number."""
    return Order(
        order_number=str(random.randint(1000, 9999)),
        customer_email="alex@example.com",
        items=["2 T-shirts", "1 mug"],
        total_dollars=42,
        problem_to_simulate=problem,
    )
