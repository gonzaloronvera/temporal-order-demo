# Temporal order demo

A small e-commerce order that shows what [Temporal](https://temporal.io) does: it keeps a multi-step process going through crashes, outages and failures, without you writing the code for it.

This README is all you need to run and present the demo. The [docs](docs/) folder has the [requirements](docs/requirements.md) (what the demo must do, and why), the [design](docs/design.md) (how it works) and the [plan](docs/plan.md) (how it was built).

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
| Task queue | Where Temporal puts work for the order service. The queue is called `orders`. | `TASK_QUEUE` in [workflow.py](order_demo/workflow.py) |
| Workflow ID | Each order is one workflow, named after its order number, such as `order-1234` | `id=` in [web.py](order_demo/web.py) |
| Durable execution | Stop the order service mid-order, start it again, and finished steps do not run again | No code needed |
| Retries | The payment service is down for a few seconds, and Temporal keeps trying | No code needed |
| Non-retryable errors | A declined card stops the order straight away | `non_retryable=True` in [activities.py](order_demo/activities.py) |
| Saga pattern | Undo the steps that worked when an order cannot continue | `undo_and_notify` in [workflow.py](order_demo/workflow.py) |
| Timer | Wait 15 seconds before shipping, even while the order service is stopped | `wait_condition` in [workflow.py](order_demo/workflow.py) |
| Update | Cancel an order, and get back "accepted" or "too late" | `cancel_order` in [workflow.py](order_demo/workflow.py) |
| Query | Ask a running order for its status | `get_status` in [workflow.py](order_demo/workflow.py) |

The inventory, payment, shipping and notification services are fake. Each one only prints a line in the order service's terminal, so you can see exactly which steps ran.

## Run it

You need:

- [uv](https://docs.astral.sh/uv/getting-started/installation/). It installs Python 3.12 for you if needed.
- The [Temporal command line](https://docs.temporal.io/cli#install), version 1.11 or later. On macOS: `brew install temporal`

Install the project's packages and run the tests. The first run downloads Temporal's test server, so it takes a little longer.

```
uv sync
uv run pytest
```

Then open three terminals in the project folder, and start one program in each, in this order. Wait until each one is ready before starting the next.

| Terminal | Command | What it is | Ready when it prints |
|---|---|---|---|
| 1 | `temporal server start-dev` | Temporal, with its web UI | `Temporal UI` and http://localhost:8233 |
| 2 | `uv run python -m order_demo.worker` | The order service | `Order service is running.` |
| 3 | `uv run python -m order_demo.web` | The demo's web page | `Web page: http://localhost:8000` |

Now you can place orders in two ways:

- **On the web page:** open http://localhost:8000, choose a problem to simulate or none, and click "Place order". The page shows the status and has a "Cancel order" button.
- **From the terminal:** open a fourth terminal and run `uv run python -m order_demo.place_order`, adding a problem to simulate if you like, such as `"card declined"`. It prints the order number, and the commands to see the order's status and to cancel it. Run those in another terminal. `place_order` waits until the order finishes and prints how it ended.

To stop, press Ctrl+C in each terminal. Temporal's development server keeps everything in memory, so stopping it deletes all orders.

## Demo script

Put the order service's terminal and Temporal's web UI where everyone can see them, next to the web page or the terminal you place orders from. Each part takes a minute or two.

**1. An order that works.** On the web page, place an order with no problem. Or run:

```
uv run python -m order_demo.place_order
```

The status shows "Can be cancelled" for 15 seconds, then "Completed". The order service prints the five steps. Open the order in Temporal's web UI: the timeline shows the five steps and the 15-second timer.

**2. The order service crashes.** Place another order. During the 15 seconds, press Ctrl+C in the order service's terminal. The web page says the status is not available, and Temporal's web UI shows "No workers polling". Wait until the 15 seconds are over, then start the order service again with `uv run python -m order_demo.worker`. It prints only shipping, payment capture and notification: steps 1 and 2 did not run again. The order ships straight away, because Temporal's timer kept counting while the order service was stopped. This is the main point of the demo.

**3. A service is down.** On the web page, choose "Payment service down for a few seconds". Or run:

```
uv run python -m order_demo.place_order "payment service down"
```

After the 15 seconds, the order service prints "the service is down" for attempts 1 and 2, then "captured". Temporal waited 1 second, then 2 seconds, between the attempts, and its web UI shows "2 retried". There is no retry code in the project: these are Temporal's defaults.

**4. A step fails for good.** On the web page, choose "Card declined", then place another order with "Order cannot be shipped". Or run:

```
uv run python -m order_demo.place_order "card declined"
uv run python -m order_demo.place_order "cannot be shipped"
```

The declined card is rejected at once, and the inventory is released. The order that cannot be shipped fails after the 15 seconds, and the order service prints the undo steps newest first: the payment hold, then the inventory. In Temporal's web UI the failed step is red, yet the workflow's status is Completed and its result is "Rejected": the workflow finished normally, and Rejected is the business outcome. You can also try "out of stock", where there is nothing to undo.

**5. The customer cancels.** Place an order with no problem and, during the 15 seconds, click "Cancel order" on the web page. From the terminal, run the cancel command that `place_order` printed, in another terminal:

```
temporal workflow update execute -w order-1234 --name cancel_order
```

The answer is "accepted", and the payment hold and inventory are released. Now show that cancelling is too late once the order has shipped. On the web page, place an order with "Payment service down for a few seconds". When the status changes to Shipped, you have about 3 seconds to click "Cancel order": the answer is "too late".

## Reading Temporal's web UI

Open an order and click the Event History tab. This is the list Temporal saves for every order, and what it uses to carry on after a crash. The newest event is at the top.

- **Activity Task Scheduled, Started and Completed** are one step: Temporal asks the order service to run it, and saves the result.
- **Timer Started and Timer Fired** are the 15-second wait. If the customer cancels, Timer Canceled replaces Timer Fired.
- **Workflow Task** events are Temporal handing the workflow code its next piece of work. They appear between the steps.
- **Workflow Execution Update Accepted and Completed** are a cancel request and its answer. Status questions (queries) are not saved, because they change nothing.
- A retried step has only one Activity Task Started event. Its Attempt shows how many tries it took.

## Project layout

```
order_demo/
    workflow.py        The order workflow: the steps, the wait, cancel and status
    activities.py      The fake services
    models.py          The order, the sample order, and the problems you can simulate
    worker.py          The order service
    web.py             The web server behind the web page
    static/index.html  The web page
    place_order.py     Places the sample order from the terminal
tests/
    test_order_workflow.py
```

To learn more, see [Temporal's documentation](https://docs.temporal.io).
