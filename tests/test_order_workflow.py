"""Tests for the order workflow.

Each test runs the real workflow and activities on a temporary Temporal server
that can skip over waits, so tests stay fast.
"""

import uuid
from concurrent.futures import ThreadPoolExecutor

from temporalio.api.enums.v1 import EventType
from temporalio.testing import WorkflowEnvironment
from temporalio.worker import Worker

from order_demo.activities import ORDER_ACTIVITIES
from order_demo.models import Item, Order
from order_demo.workflow import OrderWorkflow


def sample_order() -> Order:
    return Order(
        order_number="1001",
        customer_email="alex@example.com",
        items=[Item("T-shirt", quantity=2, unit_price_cents=1500)],
    )


async def test_order_completes_all_five_steps_in_order():
    task_queue = str(uuid.uuid4())
    async with await WorkflowEnvironment.start_time_skipping() as env:
        with ThreadPoolExecutor() as activity_threads:
            async with Worker(
                env.client,
                task_queue=task_queue,
                workflows=[OrderWorkflow],
                activities=ORDER_ACTIVITIES,
                activity_executor=activity_threads,
            ):
                handle = await env.client.start_workflow(
                    OrderWorkflow.run,
                    sample_order(),
                    id=f"order-{uuid.uuid4()}",
                    task_queue=task_queue,
                )
                result = await handle.result()

                # Read the steps back from the history that Temporal saved.
                history = await handle.fetch_history()
                steps = [
                    event.activity_task_scheduled_event_attributes.activity_type.name
                    for event in history.events
                    if event.event_type == EventType.EVENT_TYPE_ACTIVITY_TASK_SCHEDULED
                ]

    assert result == "Completed"
    assert steps == [
        "reserve_inventory",
        "authorize_payment",
        "ship_order",
        "capture_payment",
        "notify_customer",
    ]
