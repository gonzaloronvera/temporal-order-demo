"""Place a sample order from the terminal and wait for it to finish.

Run it with: uv run python -m order_demo.place_order
"""

import asyncio
import random

from order_demo.connection import connect_to_temporal
from order_demo.models import Item, Order
from order_demo.workflow import TASK_QUEUE, OrderWorkflow

WEB_UI = "http://localhost:8233"


async def main() -> None:
    client = await connect_to_temporal()
    order = Order(
        order_number=str(random.randint(1000, 9999)),
        customer_email="alex@example.com",
        items=[Item("T-shirt", quantity=2, unit_price_cents=1500), Item("Mug", quantity=1, unit_price_cents=1200)],
    )

    # The workflow is named after the order number, so the same order cannot run twice at once.
    handle = await client.start_workflow(
        OrderWorkflow.run,
        order,
        id=f"order-{order.order_number}",
        task_queue=TASK_QUEUE,
    )
    print(f"Placed order {order.order_number}.")
    print(f"Follow it at {WEB_UI}/namespaces/default/workflows/{handle.id}/{handle.first_execution_run_id}/history")
    print(f"Or in the terminal: temporal workflow show --workflow-id {handle.id}")

    result = await handle.result()
    print(f"Order {order.order_number}: {result}")


if __name__ == "__main__":
    asyncio.run(main())
