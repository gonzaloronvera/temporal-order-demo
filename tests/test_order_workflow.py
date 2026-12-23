"""Tests for the order workflow.

Each test places one order on its own temporary Temporal server, which can skip
over waits so tests stay fast. It checks how the order ends and the lines the
fake services printed.
"""

import asyncio
from datetime import timedelta

import pytest
from temporalio.testing import WorkflowEnvironment
from temporalio.worker import Worker

from order_demo.activities import ORDER_ACTIVITIES
from order_demo.models import Order
from order_demo.workflow import TASK_QUEUE, OrderWorkflow


@pytest.fixture
async def env():
    """A temporary Temporal server with an order service running on it."""
    async with (
        await WorkflowEnvironment.start_time_skipping() as env,
        Worker(
            env.client,
            task_queue=TASK_QUEUE,
            workflows=[OrderWorkflow],
            activities=ORDER_ACTIVITIES,
        ),
    ):
        yield env


async def place_order(env, problem: str | None = None):
    order = Order(
        "1001",
        "alex@example.com",
        ["2 T-shirts"],
        total_dollars=30,
        problem_to_simulate=problem,
    )
    return await env.client.start_workflow(
        OrderWorkflow.run, order, id="order-1001", task_queue=TASK_QUEUE
    )


async def test_order_completes(env, capsys):
    order = await place_order(env)
    assert await order.result() == "Completed"
    assert capsys.readouterr().out.splitlines() == [
        "Inventory: reserved 2 T-shirts for order 1001",
        "Payment: put a hold of $30 on the card for order 1001",
        "Shipping: shipped order 1001",
        "Payment: captured $30 for order 1001",
        "Notification: emailed alex@example.com that order 1001 is complete",
    ]


async def test_out_of_stock_has_nothing_to_undo(env, capsys):
    order = await place_order(env, "out of stock")
    assert await order.result() == "Rejected"
    assert capsys.readouterr().out.splitlines() == [
        "Inventory: out of stock for order 1001",
        "Notification: emailed alex@example.com that order 1001 was not completed",
    ]


async def test_card_declined_releases_the_inventory(env, capsys):
    order = await place_order(env, "card declined")
    assert await order.result() == "Rejected"
    assert capsys.readouterr().out.splitlines() == [
        "Inventory: reserved 2 T-shirts for order 1001",
        "Payment: card declined for order 1001",
        "Inventory: released the items for order 1001",
        "Notification: emailed alex@example.com that order 1001 was not completed",
    ]


async def test_cannot_be_shipped_releases_the_payment_hold_then_the_inventory(
    env, capsys
):
    order = await place_order(env, "cannot be shipped")
    assert await order.result() == "Rejected"
    assert capsys.readouterr().out.splitlines() == [
        "Inventory: reserved 2 T-shirts for order 1001",
        "Payment: put a hold of $30 on the card for order 1001",
        "Shipping: the address is invalid for order 1001",
        "Payment: released the hold of $30 for order 1001",
        "Inventory: released the items for order 1001",
        "Notification: emailed alex@example.com that order 1001 was not completed",
    ]


async def test_payment_service_down_is_retried_until_it_works(env, capsys):
    order = await place_order(env, "payment service down")
    assert await order.result() == "Completed"
    assert capsys.readouterr().out.splitlines() == [
        "Inventory: reserved 2 T-shirts for order 1001",
        "Payment: put a hold of $30 on the card for order 1001",
        "Shipping: shipped order 1001",
        "Payment: the service is down, could not capture payment for order 1001 (attempt 1)",
        "Payment: the service is down, could not capture payment for order 1001 (attempt 2)",
        "Payment: captured $30 for order 1001",
        "Notification: emailed alex@example.com that order 1001 is complete",
    ]


async def test_restarting_the_order_service_does_not_repeat_finished_steps(capsys):
    async with await WorkflowEnvironment.start_time_skipping() as env:
        # The first order service stops during the 15-second wait. With its cache off, it
        # keeps no order in memory, so Temporal gives the rest of the order to the next
        # order service. The real Temporal server does this anyway when you press Ctrl+C.
        async with Worker(
            env.client,
            task_queue=TASK_QUEUE,
            workflows=[OrderWorkflow],
            activities=ORDER_ACTIVITIES,
            max_cached_workflows=0,
        ):
            order = await place_order(env)
            while await order.query(OrderWorkflow.get_status) != "Can be cancelled":
                await asyncio.sleep(0.1)

        # A second order service finishes the order.
        async with Worker(
            env.client,
            task_queue=TASK_QUEUE,
            workflows=[OrderWorkflow],
            activities=ORDER_ACTIVITIES,
        ):
            assert await order.result() == "Completed"

    assert capsys.readouterr().out.splitlines() == [
        "Inventory: reserved 2 T-shirts for order 1001",
        "Payment: put a hold of $30 on the card for order 1001",
        "Shipping: shipped order 1001",
        "Payment: captured $30 for order 1001",
        "Notification: emailed alex@example.com that order 1001 is complete",
    ]


async def test_cancelling_before_shipping_releases_the_payment_hold_then_the_inventory(
    env, capsys
):
    order = await place_order(env)
    assert await order.execute_update(OrderWorkflow.cancel_order) == "accepted"
    assert await order.result() == "Cancelled"
    assert capsys.readouterr().out.splitlines() == [
        "Inventory: reserved 2 T-shirts for order 1001",
        "Payment: put a hold of $30 on the card for order 1001",
        "Payment: released the hold of $30 for order 1001",
        "Inventory: released the items for order 1001",
        "Notification: emailed alex@example.com that order 1001 was not completed",
    ]


async def test_cancelling_after_shipping_is_too_late(env):
    # The payment service is down for a few seconds, which keeps the order
    # running after it has shipped, so there is time to try to cancel.
    order = await place_order(env, "payment service down")
    await env.sleep(timedelta(seconds=16))  # Skip past the 15-second wait
    while await order.query(OrderWorkflow.get_status) != "Shipped":
        await asyncio.sleep(0.1)
    assert await order.execute_update(OrderWorkflow.cancel_order) == "too late"
    assert await order.result() == "Completed"
