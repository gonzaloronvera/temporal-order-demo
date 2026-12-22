"""Tests for the order workflow.

Each test places one order on its own temporary Temporal server, which can skip
over waits so tests stay fast. It checks how the order ends and the lines the
fake services printed.
"""

from temporalio.testing import WorkflowEnvironment
from temporalio.worker import Worker

from order_demo.activities import ORDER_ACTIVITIES
from order_demo.models import Order
from order_demo.workflow import TASK_QUEUE, OrderWorkflow


async def place_order(problem: str | None = None) -> str:
    order = Order("1001", "alex@example.com", ["2 T-shirts"], total_dollars=30, problem_to_simulate=problem)
    async with await WorkflowEnvironment.start_time_skipping() as env:
        async with Worker(env.client, task_queue=TASK_QUEUE, workflows=[OrderWorkflow], activities=ORDER_ACTIVITIES):
            return await env.client.execute_workflow(OrderWorkflow.run, order, id="order-1001", task_queue=TASK_QUEUE)


async def test_order_completes(capsys):
    assert await place_order() == "Completed"
    assert capsys.readouterr().out.splitlines() == [
        "Inventory: reserved 2 T-shirts for order 1001",
        "Payment: put a hold of $30 on the card for order 1001",
        "Shipping: shipped order 1001",
        "Payment: captured $30 for order 1001",
        "Notification: emailed alex@example.com that order 1001 is complete",
    ]


async def test_out_of_stock_has_nothing_to_undo(capsys):
    assert await place_order("out of stock") == "Rejected"
    assert capsys.readouterr().out.splitlines() == [
        "Inventory: out of stock for order 1001",
        "Notification: emailed alex@example.com that order 1001 was not completed",
    ]


async def test_card_declined_releases_the_inventory(capsys):
    assert await place_order("card declined") == "Rejected"
    assert capsys.readouterr().out.splitlines() == [
        "Inventory: reserved 2 T-shirts for order 1001",
        "Payment: card declined for order 1001",
        "Inventory: released the items for order 1001",
        "Notification: emailed alex@example.com that order 1001 was not completed",
    ]


async def test_cannot_be_shipped_releases_the_payment_hold_then_the_inventory(capsys):
    assert await place_order("cannot be shipped") == "Rejected"
    assert capsys.readouterr().out.splitlines() == [
        "Inventory: reserved 2 T-shirts for order 1001",
        "Payment: put a hold of $30 on the card for order 1001",
        "Shipping: the address is invalid for order 1001",
        "Payment: released the hold of $30 for order 1001",
        "Inventory: released the items for order 1001",
        "Notification: emailed alex@example.com that order 1001 was not completed",
    ]


async def test_payment_service_down_is_retried_until_it_works(capsys):
    assert await place_order("payment service down") == "Completed"
    assert capsys.readouterr().out.splitlines() == [
        "Inventory: reserved 2 T-shirts for order 1001",
        "Payment: put a hold of $30 on the card for order 1001",
        "Shipping: shipped order 1001",
        "Payment: the service is down, could not capture payment for order 1001",
        "Payment: the service is down, could not capture payment for order 1001",
        "Payment: captured $30 for order 1001",
        "Notification: emailed alex@example.com that order 1001 is complete",
    ]
