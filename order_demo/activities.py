"""Activities: the steps that call other services.

The services are fake. Each one only prints a line, so you can see in the
order service's terminal exactly which steps ran, and how often.

A permanent failure, such as a declined card, raises an error marked
`non_retryable`, so Temporal does not try again. Any other error is temporary,
and Temporal keeps trying until the call works.

These activities are `async` because they only print. An activity that makes
a slow call with a library that is not async should be a regular function.
"""

from temporalio import activity
from temporalio.exceptions import ApplicationError

from order_demo.models import Order


@activity.defn
async def reserve_inventory(order: Order) -> None:
    if order.problem_to_simulate == "out of stock":
        print(f"Inventory: out of stock for order {order.order_number}")
        raise ApplicationError("Out of stock", non_retryable=True)
    print(f"Inventory: reserved {', '.join(order.items)} for order {order.order_number}")


@activity.defn
async def authorize_payment(order: Order) -> None:
    if order.problem_to_simulate == "card declined":
        print(f"Payment: card declined for order {order.order_number}")
        raise ApplicationError("Card declined", non_retryable=True)
    print(f"Payment: put a hold of ${order.total_dollars} on the card for order {order.order_number}")


@activity.defn
async def ship_order(order: Order) -> None:
    if order.problem_to_simulate == "cannot be shipped":
        print(f"Shipping: the address is invalid for order {order.order_number}")
        raise ApplicationError("The address is invalid", non_retryable=True)
    print(f"Shipping: shipped order {order.order_number}")


@activity.defn
async def capture_payment(order: Order) -> None:
    # Temporal counts the attempts, starting at 1. The service is down for the first two.
    if order.problem_to_simulate == "payment service down" and activity.info().attempt <= 2:
        print(f"Payment: the service is down, could not capture payment for order {order.order_number}")
        raise RuntimeError("The payment service is down")
    print(f"Payment: captured ${order.total_dollars} for order {order.order_number}")


@activity.defn
async def notify_customer(order: Order) -> None:
    print(f"Notification: emailed {order.customer_email} that order {order.order_number} is complete")


# Undo steps, used when an order cannot be completed.


@activity.defn
async def release_inventory(order: Order) -> None:
    print(f"Inventory: released the items for order {order.order_number}")


@activity.defn
async def release_payment_hold(order: Order) -> None:
    print(f"Payment: released the hold of ${order.total_dollars} for order {order.order_number}")


@activity.defn
async def notify_order_not_completed(order: Order) -> None:
    print(f"Notification: emailed {order.customer_email} that order {order.order_number} was not completed")


# Every activity the order service must be able to run.
ORDER_ACTIVITIES = [
    reserve_inventory,
    authorize_payment,
    ship_order,
    capture_payment,
    notify_customer,
    release_inventory,
    release_payment_hold,
    notify_order_not_completed,
]
