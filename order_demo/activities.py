"""Activities: the steps that call other services. The services are fake and only print a line."""

from temporalio import activity
from temporalio.exceptions import ApplicationError

from order_demo.models import Order


@activity.defn
async def reserve_inventory(order: Order) -> None:
    if order.problem_to_simulate == "out of stock":
        print(f"Inventory: out of stock for order {order.order_number}")
        raise ApplicationError("Out of stock", non_retryable=True)
    print(
        f"Inventory: reserved {', '.join(order.items)} for order {order.order_number}"
    )


@activity.defn
async def authorize_payment(order: Order) -> None:
    if order.problem_to_simulate == "card declined":
        print(f"Payment: card declined for order {order.order_number}")
        raise ApplicationError("Card declined", non_retryable=True)
    print(
        f"Payment: put a hold of ${order.total_dollars} on the card for order {order.order_number}"
    )


@activity.defn
async def ship_order(order: Order) -> None:
    if order.problem_to_simulate == "cannot be shipped":
        print(f"Shipping: the address is invalid for order {order.order_number}")
        raise ApplicationError("The address is invalid", non_retryable=True)
    print(f"Shipping: shipped order {order.order_number}")


@activity.defn
async def capture_payment(order: Order) -> None:
    attempt = activity.info().attempt  # Temporal counts the attempts, starting at 1
    if order.problem_to_simulate == "payment service down" and attempt <= 2:
        print(
            f"Payment: the service is down, could not capture payment for order {order.order_number} (attempt {attempt})"
        )
        raise RuntimeError("The payment service is down")
    print(f"Payment: captured ${order.total_dollars} for order {order.order_number}")


@activity.defn
async def notify_customer(order: Order) -> None:
    print(
        f"Notification: emailed {order.customer_email} that order {order.order_number} is complete"
    )


@activity.defn
async def release_inventory(order: Order) -> None:
    print(f"Inventory: released the items for order {order.order_number}")


@activity.defn
async def release_payment_hold(order: Order) -> None:
    print(
        f"Payment: released the hold of ${order.total_dollars} for order {order.order_number}"
    )


@activity.defn
async def notify_order_not_completed(order: Order) -> None:
    print(
        f"Notification: emailed {order.customer_email} that order {order.order_number} was not completed"
    )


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
