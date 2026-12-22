"""The order service: a Temporal worker that runs the order workflow and its activities.

Run it with: uv run python -m order_demo.worker
Stop it with Ctrl+C.
"""

import asyncio
import logging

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
    # Temporal prints an error trace whenever an activity fails. The fake services
    # already print what went wrong, so hide those traces to keep the demo readable.
    logging.getLogger("temporalio.activity").setLevel(logging.ERROR)
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Order service stopped.")
