"""Tests for the order workflow.

Each test starts its own temporary Temporal server, which can skip over waits
so tests stay fast, and runs the real workflow and activities on it.
"""

from temporalio.testing import WorkflowEnvironment
from temporalio.worker import Worker

from order_demo.activities import ORDER_ACTIVITIES
from order_demo.models import Order
from order_demo.workflow import TASK_QUEUE, OrderWorkflow


async def test_order_completes_all_five_steps_in_order(capsys):
    order = Order(order_number="1001", customer_email="alex@example.com", items=["2 T-shirts"], total_dollars=30)

    async with await WorkflowEnvironment.start_time_skipping() as env:
        async with Worker(env.client, task_queue=TASK_QUEUE, workflows=[OrderWorkflow], activities=ORDER_ACTIVITIES):
            result = await env.client.execute_workflow(OrderWorkflow.run, order, id="order-1001", task_queue=TASK_QUEUE)

    assert result == "Completed"
    assert capsys.readouterr().out.splitlines() == [
        "Inventory: reserved 2 T-shirts for order 1001",
        "Payment: put a hold of $30 on the card for order 1001",
        "Shipping: shipped order 1001",
        "Payment: captured $30 for order 1001",
        "Notification: emailed alex@example.com that order 1001 is complete",
    ]
