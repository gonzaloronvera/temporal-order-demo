"""Activities: the steps that call other services.

The services are fake. Each one only writes a message to the log, so you can
see in the order service's terminal exactly which steps ran, and how often.

Every call includes the order, and with it the order number. A real service
would use the order number to ignore a call it has already handled, because
Temporal may run an activity more than once.
"""

import logging

from temporalio import activity

from order_demo.models import Order, format_money

log = logging.getLogger("other_services")


@activity.defn
def reserve_inventory(order: Order) -> None:
    item_count = sum(item.quantity for item in order.items)
    log.info("Inventory: reserved %d items for order %s", item_count, order.order_number)


@activity.defn
def authorize_payment(order: Order) -> None:
    log.info(
        "Payment: put a hold of %s on the card for order %s",
        format_money(order.total_cents),
        order.order_number,
    )


@activity.defn
def ship_order(order: Order) -> None:
    log.info("Shipping: shipped order %s", order.order_number)


@activity.defn
def capture_payment(order: Order) -> None:
    log.info(
        "Payment: captured %s for order %s",
        format_money(order.total_cents),
        order.order_number,
    )


@activity.defn
def notify_customer(order: Order) -> None:
    log.info(
        "Notification: emailed %s that order %s is complete",
        order.customer_email,
        order.order_number,
    )


# Every activity the order service must be able to run.
ORDER_ACTIVITIES = [
    reserve_inventory,
    authorize_payment,
    ship_order,
    capture_payment,
    notify_customer,
]
