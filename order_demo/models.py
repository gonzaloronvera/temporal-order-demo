"""The data that travels through an order."""

from dataclasses import dataclass

# Problems the person giving the demo can simulate.
PROBLEMS = ["out of stock", "card declined", "cannot be shipped", "payment service down"]


@dataclass
class Order:
    order_number: str
    customer_email: str
    items: list[str]
    total_dollars: int
    problem_to_simulate: str | None = None  # One of PROBLEMS, or None for no problem
