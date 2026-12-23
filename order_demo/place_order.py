"""Place a sample order from the terminal and wait for it to finish."""

import argparse
import asyncio

from temporalio.client import Client

from order_demo.models import PROBLEMS, sample_order
from order_demo.workflow import TASK_QUEUE, OrderWorkflow


async def main(problem: str | None) -> None:
    client = await Client.connect("localhost:7233")
    order = sample_order(problem)

    # The workflow is named after the order number, so the same order cannot run twice at once.
    workflow_id = f"order-{order.order_number}"
    print(f"Placing order {order.order_number} (the order service must be running).")
    print(
        f"Follow it at http://localhost:8233/namespaces/default/workflows/{workflow_id}"
    )
    print(
        f"See its status with: temporal workflow query -w {workflow_id} --name get_status"
    )
    print(
        f"Cancel it within 15 seconds with: temporal workflow update execute -w {workflow_id} --name cancel_order"
    )
    result = await client.execute_workflow(
        OrderWorkflow.run, order, id=workflow_id, task_queue=TASK_QUEUE
    )
    print(f"Order {order.order_number}: {result}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Place a sample order.")
    parser.add_argument(
        "problem", nargs="?", choices=PROBLEMS, help="a problem to simulate"
    )
    asyncio.run(main(parser.parse_args().problem))
