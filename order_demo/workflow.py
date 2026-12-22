"""The order workflow: the steps of an order, in order.

Temporal saves the result of every activity. If the order service stops and
starts again, Temporal replays this code, and activities that already finished
return their saved result instead of running again.
"""

from datetime import timedelta

from temporalio import workflow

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
        await workflow.execute_activity(activities.reserve_inventory, order, start_to_close_timeout=CALL_TIME_LIMIT)
        await workflow.execute_activity(activities.authorize_payment, order, start_to_close_timeout=CALL_TIME_LIMIT)
        await workflow.execute_activity(activities.ship_order, order, start_to_close_timeout=CALL_TIME_LIMIT)
        await workflow.execute_activity(activities.capture_payment, order, start_to_close_timeout=CALL_TIME_LIMIT)
        await workflow.execute_activity(activities.notify_customer, order, start_to_close_timeout=CALL_TIME_LIMIT)
        return "Completed"
