# Temporal order demo

A small e-commerce order that shows what [Temporal](https://temporal.io) does: it keeps a multi-step process going through crashes, outages and failures, without you writing the code for it.

## The order process

When everything works, an order takes five steps.

```mermaid
%%{init: {'sequence': {'mirrorActors': false}}}%%
sequenceDiagram
    participant Customer
    participant Order service
    participant Other services

    Customer->>Order service: Place order
    Order service->>Other services: 1. Reserve inventory
    Order service->>Other services: 2. Authorize payment
    Order service->>Other services: 3. Ship order
    Order service->>Other services: 4. Capture payment
    Order service->>Customer: 5. Notify customer
```

Authorizing puts a hold on the customer's money. Capturing actually takes it.

## The problem

Now suppose the order service crashes after step 2.

```mermaid
%%{init: {'sequence': {'mirrorActors': false}}}%%
sequenceDiagram
    participant Customer
    participant Order service
    participant Other services

    Customer->>Order service: Place order
    Order service->>Other services: 1. Reserve inventory
    Order service->>Other services: 2. Authorize payment
    Note over Order service: Crashes
```

Steps 3 to 5 never happen, so stock stays reserved and money stays on hold. After restarting, the order service does not know what it already did, and starting over would reserve stock and hold money a second time.

Any step can also fail: an item is out of stock, a card is declined, a service is down. Handling all this yourself means saving progress after every step, resuming unfinished orders, retrying failed calls and undoing earlier steps. None of that is business logic.

## The solution

The order is written as a Temporal workflow. Temporal saves each step as it completes, so after a crash the order service carries on from where it stopped.

```mermaid
%%{init: {'sequence': {'mirrorActors': false}}}%%
sequenceDiagram
    participant Customer
    participant Temporal
    participant Order service
    participant Other services

    Customer->>Temporal: Place order
    Temporal->>Order service: Start order
    Order service->>Other services: 1. Reserve inventory
    Order service->>Temporal: Save step 1
    Order service->>Other services: 2. Authorize payment
    Order service->>Temporal: Save step 2
    Note over Order service: Crashes and<br/>restarts
    Temporal->>Order service: Steps 1 and 2 are done
    Order service->>Other services: 3. Ship order
    Order service->>Other services: 4. Capture payment
    Order service->>Customer: 5. Notify customer
```

## What the demo shows

| Temporal feature | In this demo | Where in the code |
|---|---|---|
| Workflow | The five steps of an order, written as ordinary code | `OrderWorkflow.run` in [workflow.py](order_demo/workflow.py) |
| Activity | One step that calls another service | [activities.py](order_demo/activities.py) |
| Worker | The order service, which runs the workflow and its activities | [worker.py](order_demo/worker.py) |
| Durable execution | Stop the order service mid-order, start it again, and no step runs twice | No code needed |
| Retries | The payment service is down for a few seconds, and Temporal keeps trying | No code needed |
| Non-retryable errors | A declined card stops the order straight away | `non_retryable=True` in [activities.py](order_demo/activities.py) |
| Saga pattern | Undo the steps that worked when an order cannot continue | `undo` in [workflow.py](order_demo/workflow.py) |
| Timer | Wait 15 seconds before shipping, even while the order service is stopped | `wait_condition` in [workflow.py](order_demo/workflow.py) |
| Update | Cancel an order, and get back "accepted" or "too late" | `cancel_order` in [workflow.py](order_demo/workflow.py) |
| Query | Ask a running order for its status | `get_status` in [workflow.py](order_demo/workflow.py) |

The inventory, payment, shipping and notification services are fake. Each one only prints a line in the order service's terminal, so you can see exactly which steps ran.

## Run it

You need:

- Python 3.12 or later
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- The [Temporal command line](https://docs.temporal.io/cli#install), version 1.11 or later. On macOS: `brew install temporal`

Install the project's packages, then check that everything works:

```
uv sync
uv run pytest
```

Then open three terminals in the project folder.

| Terminal | Command | What it is |
|---|---|---|
| 1 | `temporal server start-dev` | Temporal, with its web UI at http://localhost:8233 |
| 2 | `uv run python -m order_demo.worker` | The order service |
| 3 | `uv run python -m order_demo.web` | The demo's web page at http://localhost:8000 |

Open http://localhost:8000 and place an order. The development server keeps everything in memory, so stopping it clears all orders.

You can also work from the terminal instead of the web page:

```
uv run python -m order_demo.place_order
uv run python -m order_demo.place_order "card declined"
temporal workflow update execute -w order-1234 --name cancel_order
temporal workflow query -w order-1234 --name get_status
```

## Demo script

Put the web page, the order service's terminal and Temporal's web UI side by side. Each part takes a minute or two.

**1. An order that works.** Place an order with no problem. The status moves from Processing to Waiting for cancellation to Completed, and the order service prints the five steps. Click "See it in Temporal's web UI": the timeline shows the five steps and the 15-second timer.

**2. The order service crashes.** Place another order. During the 15-second wait, press Ctrl+C in the order service's terminal. The web page says the status is not available, and Temporal's web UI shows "No workers polling". Start the order service again. It prints only shipping, payment capture and notification: steps 1 and 2 did not run again. This is the main point of the demo.

**3. A service is down.** Choose "Payment service down for a few seconds" and place an order. The order service prints two failed attempts, then success. Temporal's web UI shows "2 retried". There is no retry code in the project: these are Temporal's defaults.

**4. A step fails for good.** Choose "Card declined", then "Order cannot be shipped". The order service prints the undo steps, newest first. In Temporal's web UI, the failed step is red. The order's status there is Completed and its result is Rejected: the workflow finished normally, and Rejected is the business outcome.

**5. The customer cancels.** Place an order and click "Cancel order" during the wait. The answer is "accepted", and the payment hold and inventory are released. Then choose "Payment service down for a few seconds", wait until the status is Shipped, and click "Cancel order": the answer is "too late".

## Project layout

```
order_demo/
    workflow.py        The order workflow: the steps, the wait, cancel and status
    activities.py      The fake services
    models.py          The order, and the problems you can simulate
    worker.py          The order service
    web.py             The web server behind the web page
    static/index.html  The web page
    place_order.py     Places an order from the terminal
tests/
    test_order_workflow.py
docs/
    requirements.md    What the demo must do, and why
    design.md          How it works
    plan.md            How it was built, milestone by milestone
```

To learn more, see [Temporal's documentation](https://docs.temporal.io).
