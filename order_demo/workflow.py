"""The order workflow: the steps of an order, in order.

Temporal saves the result of every activity. If the order service stops and
starts again, Temporal replays this code, and activities that already finished
return their saved result instead of running again.

When a call fails for a temporary reason, such as a service being down,
Temporal tries it again. By default it pauses 1 second, then 2, 4, 8 and so on,
and keeps trying until the call works.
"""

import asyncio
from datetime import timedelta

from temporalio import workflow
from temporalio.exceptions import ActivityError

# Activities and models are imported this way so Temporal's workflow sandbox
# does not reload them every time it runs the workflow.
with workflow.unsafe.imports_passed_through():
    from order_demo import activities
    from order_demo.models import Order

TASK_QUEUE = "orders"

# If another service has not answered within this time, the attempt has failed.
CALL_TIME_LIMIT = timedelta(seconds=10)

# How long the customer has to cancel before the order ships.
CANCELLATION_WAIT = timedelta(seconds=15)


@workflow.defn
class OrderWorkflow:
    def __init__(self) -> None:
        self.status = "Processing"
        self.cancel_requested = False

    @workflow.query
    def get_status(self) -> str:
        """A query: anyone can ask the running workflow for its status."""
        return self.status

    @workflow.update
    def cancel_order(self) -> str:
        """An update: a request to the running workflow, which answers it."""
        if self.status in ["Processing", "Waiting for cancellation"]:
            self.cancel_requested = True
            return "accepted"
        return "too late"

    @workflow.run
    async def run(self, order: Order) -> str:
        # Each step that works adds the step that would undo it.
        undo_steps = []
        try:
            await workflow.execute_activity(
                activities.reserve_inventory, order, start_to_close_timeout=CALL_TIME_LIMIT
            )
            undo_steps.append(activities.release_inventory)

            await workflow.execute_activity(
                activities.authorize_payment, order, start_to_close_timeout=CALL_TIME_LIMIT
            )
            undo_steps.append(activities.release_payment_hold)

            self.status = "Waiting for cancellation"
            # A Temporal timer: it keeps counting even while the order service is stopped.
            try:
                await workflow.wait_condition(lambda: self.cancel_requested, timeout=CANCELLATION_WAIT)
            except asyncio.TimeoutError:
                pass  # 15 seconds passed and nobody cancelled

            if self.cancel_requested:
                await self.undo(undo_steps, order)
                self.status = "Cancelled"
                return self.status

            self.status = "Shipping"
            await workflow.execute_activity(
                activities.ship_order, order, start_to_close_timeout=CALL_TIME_LIMIT
            )
        except ActivityError:
            # A step failed permanently, such as a declined card. Temporary failures
            # never get here, because Temporal keeps retrying them.
            await self.undo(undo_steps, order)
            self.status = "Rejected"
            return self.status

        # The order has shipped, so these steps are never undone. If they fail,
        # Temporal keeps trying until they work.
        self.status = "Shipped"
        await workflow.execute_activity(
            activities.capture_payment, order, start_to_close_timeout=CALL_TIME_LIMIT
        )
        await workflow.execute_activity(
            activities.notify_customer, order, start_to_close_timeout=CALL_TIME_LIMIT
        )
        self.status = "Completed"
        return self.status

    async def undo(self, undo_steps: list, order: Order) -> None:
        """Undo the steps that worked, newest first, and tell the customer: the saga pattern."""
        for undo_step in reversed(undo_steps):
            await workflow.execute_activity(undo_step, order, start_to_close_timeout=CALL_TIME_LIMIT)
        await workflow.execute_activity(
            activities.notify_order_not_completed, order, start_to_close_timeout=CALL_TIME_LIMIT
        )
