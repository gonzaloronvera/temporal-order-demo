"""The order workflow: the steps of an order, in order.

Temporal saves the result of every activity. If the order service stops and
starts again, Temporal replays this code, and activities that already finished
return their saved result instead of running again.

When a call fails for a temporary reason, such as a service being down,
Temporal tries it again. By default it pauses 1 second, then 2, 4, 8 and so on,
and keeps trying until the call works.
"""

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


@workflow.defn
class OrderWorkflow:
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

            await workflow.execute_activity(
                activities.ship_order, order, start_to_close_timeout=CALL_TIME_LIMIT
            )
        except ActivityError:
            # A step failed permanently, such as a declined card. Temporary failures
            # never get here, because Temporal keeps retrying them. Undo the steps
            # that worked, newest first: this is the saga pattern.
            for undo_step in reversed(undo_steps):
                await workflow.execute_activity(
                    undo_step, order, start_to_close_timeout=CALL_TIME_LIMIT
                )
            await workflow.execute_activity(
                activities.notify_order_not_completed, order, start_to_close_timeout=CALL_TIME_LIMIT
            )
            return "Rejected"

        # The order has shipped, so these steps are never undone. If they fail,
        # Temporal keeps trying until they work.
        await workflow.execute_activity(
            activities.capture_payment, order, start_to_close_timeout=CALL_TIME_LIMIT
        )
        await workflow.execute_activity(
            activities.notify_customer, order, start_to_close_timeout=CALL_TIME_LIMIT
        )
        return "Completed"
