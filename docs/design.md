# Order Fulfillment Demo: Design

Status: approved

This document explains how the demo does what [requirements.md](requirements.md) asks for. Sections 1 to 4 explain how it works. Section 5 has the details behind the code.

## 1. One order, from start to finish

```mermaid
%%{init: {'sequence': {'mirrorActors': false}}}%%
sequenceDiagram
    participant Web page
    participant Temporal
    participant Order service
    participant Other services

    Web page->>Temporal: Place order
    Temporal->>Order service: Start the workflow
    Order service->>Other services: 1. Reserve inventory
    Order service->>Other services: 2. Authorize payment
    Note over Order service: Wait 15 seconds
    Order service->>Other services: 3. Ship order
    Order service->>Other services: 4. Capture payment
    Order service->>Other services: 5. Notify customer
```

- **Web page:** where you place an order.
- **Temporal:** remembers how far each order has got.
- **Order service:** our Python program. It does the steps.
- **Other services:** inventory, payment, shipping and notification. They are fake, and only print a line in the order service's terminal.

## 2. The code behind it

Temporal uses three words for the parts of our program:

- A **workflow** is the list of steps, written as ordinary code.
- An **activity** is one step that talks to another service.
- A **worker** is the program that runs them. Our order service is a worker.
- A **task queue** is where Temporal puts work for workers. Our order service takes its work from the `orders` queue.

The workflow looks like this. It is simplified: `do` stands for "run this activity".

```python
async def run(order):
    await do(reserve_inventory, order)
    await do(authorize_payment, order)
    await wait_for_cancellation(seconds=15)
    await do(ship_order, order)
    await do(capture_payment, order)
    await do(notify_customer, order)
```

Temporal saves the result of each activity in the order's **event history**. If the order service stops and starts again, finished activities do not run again.

This is how it works. When the order service starts again, it runs the workflow code from the top. Each activity that is already in the history returns its saved result at once, without calling the other service. The code soon reaches the first step that has not finished, and carries on from there. This is called **replay**.

Replay only works if the workflow code makes the same choices every time it runs. So anything that talks to the outside world, or depends on the time or on chance, goes in an activity. Temporal runs workflow code in a **sandbox** that catches common mistakes of this kind.

## 3. When something goes wrong

There are only two kinds of failure.

| Kind | Example | What happens |
|---|---|---|
| Temporary | The payment service is down | Temporal tries again until it works. We write no code for this. |
| Permanent | The card is declined | The order stops, earlier steps are undone and the customer is told |

This is what gets undone:

| The order stops because | Undo |
|---|---|
| An item is out of stock | Nothing |
| The card is declined | Release the inventory |
| The customer cancels | Release the payment hold, then release the inventory |
| The order cannot be shipped | Release the payment hold, then release the inventory |

Undoing earlier steps like this is called the **saga pattern**.

## 4. What the customer can do

| Action | How it works in Temporal |
|---|---|
| See the order status | A **query**: the web page asks the running workflow a question |
| Cancel the order | An **update**: the web page sends a request to the running workflow and gets back "accepted" or "too late" |

The status is one of: Processing, Waiting for cancellation, Shipping, Shipped, Completed, Rejected or Cancelled.

The order service runs the workflow code, so it is the one that answers both. While it is stopped, the status is not available and the web page turns the cancel button off. Temporal keeps a cancel request sent from the terminal, and the order handles it when the order service starts again.

## 5. Details for building

### Demo scenarios

The web page has a "Simulate a problem" list, used by the person giving the demo. Pick one before placing an order.

| Simulate | What happens | Order ends as |
|---|---|---|
| Nothing | All five steps work | Completed |
| Item out of stock | Step 1 fails. There is nothing to undo. | Rejected |
| Card declined | Step 2 fails. Release the inventory. | Rejected |
| Order cannot be shipped, for example because the address is invalid | Step 3 fails. Release the payment hold, then release the inventory. | Rejected |
| Payment service down for a few seconds | Step 4 fails twice, then works | Completed |

Two more scenarios are things you do during the 15-second wait.

| What you do | What happens | Order ends as |
|---|---|---|
| Press cancel | Release the payment hold, then release the inventory | Cancelled |
| Stop the order service, then start it again | It carries on with step 3. The order service's terminal shows that steps 1 and 2 did not run again. | Completed |

### Retry settings

When a call to another service fails for a temporary reason, Temporal tries it again. Only the time limit is set in our code. The other settings are Temporal's defaults.

| Setting | Value | What it means |
|---|---|---|
| Time limit for a call | 10 seconds | If the service has not answered by then, this attempt has failed |
| Pause before trying again | 1, 2, 4, 8 seconds and so on | The pause doubles after each failure, up to 100 seconds |
| Number of attempts | No limit | Temporal keeps trying until the call works |

For example, if a service never answers, the first attempt is dropped after 10 seconds. Temporal pauses 1 second and makes the second attempt. That one is dropped 10 seconds later, and the pause is then 2 seconds.

A permanent failure, such as a declined card, is marked "do not retry" in the activity.

### Repeated calls

An activity can run more than once, for example if the service stops just before the result is saved. Every call includes the order number, so that a real service could ignore a repeat.

### Order numbers

Each order's workflow is named after its order number, such as `order-1001`. Temporal will not run two workflows with the same name at the same time.

### Files and tools

```
order_demo/
    models.py          The order, and the problems you can simulate
    activities.py      The calls to the fake services
    workflow.py        The workflow
    worker.py          Starts the order service
    place_order.py     Places a sample order from the terminal
    web.py             Web server behind the web page
    static/index.html  Web page
tests/
    test_order_workflow.py
pyproject.toml
README.md
```

Python 3.12, `uv`, the Temporal Python SDK, FastAPI for the web server and pytest for tests. Temporal runs locally with `temporal server start-dev`.

### Testing

Tests run the real workflow and skip over the 15-second wait. They cover each scenario except stopping the order service, plus cancelling too late.

### Build order

See the [development plan](plan.md).
