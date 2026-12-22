"""The order service: a Temporal worker that runs the order workflow and its activities.

Run it with: uv run python -m order_demo.worker
Stop it with Ctrl+C.
"""

import asyncio

from temporalio.client import Client
from temporalio.worker import Worker

from order_demo.activities import ORDER_ACTIVITIES
from order_demo.workflow import TASK_QUEUE, OrderWorkflow


async def main() -> None:
    client = await Client.connect("localhost:7233")
    worker = Worker(client, task_queue=TASK_QUEUE, workflows=[OrderWorkflow], activities=ORDER_ACTIVITIES)
    print("Order service is running. Press Ctrl+C to stop it.")
    await worker.run()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Order service stopped.")
