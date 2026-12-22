"""The order service: a Temporal worker that runs the order workflow and its activities.

Run it with: uv run python -m order_demo.worker
Stop it with Ctrl+C.
"""

import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor

from temporalio.worker import Worker

from order_demo.activities import ORDER_ACTIVITIES
from order_demo.connection import connect_to_temporal
from order_demo.workflow import TASK_QUEUE, OrderWorkflow


async def main() -> None:
    client = await connect_to_temporal()

    # The activities are regular functions, so they run on these threads.
    with ThreadPoolExecutor(max_workers=10) as activity_threads:
        worker = Worker(
            client,
            task_queue=TASK_QUEUE,
            workflows=[OrderWorkflow],
            activities=ORDER_ACTIVITIES,
            activity_executor=activity_threads,
        )
        print("Order service is running. Press Ctrl+C to stop it.")
        await worker.run()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Order service stopped.")
