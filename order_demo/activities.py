"""Activities: the steps that call other services.

The services are fake. Each one only prints a line, so you can see in the
order service's terminal exactly which steps ran, and how often.

These activities are `async` because they only print. An activity that makes
a slow call with a library that is not async should be a regular function.
"""

from temporalio import activity

from order_demo.models import Order


@activity.defn
async def reserve_inventory(order: Order) -> None:
    print(f"Inventory: reserved {', '.join(order.items)} for order {order.order_number}")


@activity.defn
async def authorize_payment(order: Order) -> None:
    print(f"Payment: put a hold of ${order.total_dollars} on the card for order {order.order_number}")


@activity.defn
async def ship_order(order: Order) -> None:
    print(f"Shipping: shipped order {order.order_number}")


@activity.defn
async def capture_payment(order: Order) -> None:
    print(f"Payment: captured ${order.total_dollars} for order {order.order_number}")


@activity.defn
async def notify_customer(order: Order) -> None:
    print(f"Notification: emailed {order.customer_email} that order {order.order_number} is complete")


# Every activity the order service must be able to run.
ORDER_ACTIVITIES = [reserve_inventory, authorize_payment, ship_order, capture_payment, notify_customer]
