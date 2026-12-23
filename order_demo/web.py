"""The web server behind the demo's web page. It starts, queries and cancels orders through Temporal."""

from contextlib import asynccontextmanager
from datetime import timedelta
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.responses import FileResponse
from temporalio.client import Client, WorkflowUpdateRPCTimeoutOrCancelledError
from temporalio.service import RPCError

from order_demo.models import sample_order
from order_demo.workflow import TASK_QUEUE, OrderWorkflow

# A workflow can only answer while the order service is running.
# If it has not answered within this time, the order service is stopped.
ANSWER_TIME_LIMIT = timedelta(seconds=2)


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.temporal = await Client.connect("localhost:7233")
    yield


app = FastAPI(lifespan=lifespan)


@app.get("/")
async def web_page():
    return FileResponse(Path(__file__).parent / "static" / "index.html")


@app.post("/orders")
async def place_order(problem: str | None = None):
    order = sample_order(problem)
    await app.state.temporal.start_workflow(
        OrderWorkflow.run,
        order,
        id=f"order-{order.order_number}",
        task_queue=TASK_QUEUE,
    )
    return {"order_number": order.order_number}


@app.get("/orders/{order_number}/status")
async def order_status(order_number: str):
    order_workflow = app.state.temporal.get_workflow_handle(f"order-{order_number}")
    try:
        status = await order_workflow.query(
            OrderWorkflow.get_status, rpc_timeout=ANSWER_TIME_LIMIT
        )
    except RPCError:
        status = None  # The order service is stopped
    return {"status": status}


@app.post("/orders/{order_number}/cancel")
async def cancel_order(order_number: str):
    order_workflow = app.state.temporal.get_workflow_handle(f"order-{order_number}")
    try:
        answer = await order_workflow.execute_update(
            OrderWorkflow.cancel_order, rpc_timeout=ANSWER_TIME_LIMIT
        )
    except WorkflowUpdateRPCTimeoutOrCancelledError:
        answer = "no answer yet, the order service is stopped. The order may still be cancelled when it starts again"
    except RPCError:
        answer = "too late, the order has finished"
    return {"answer": answer}


if __name__ == "__main__":
    print("Web page: http://localhost:8000")
    uvicorn.run(app, port=8000, log_level="warning")
