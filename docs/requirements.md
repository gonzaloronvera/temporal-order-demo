# Temporal order demo: Requirements

## 1. The problem and the solution

The [README](../README.md) explains, with diagrams, the five steps of an order, what goes wrong when the order service crashes, and how Temporal solves it. This section adds what the README leaves out.

### What else can go wrong

Every step can fail, and a failure partway leaves the order half done.

| Step that fails | Example | What happens if nobody handles it |
|---|---|---|
| 1. Reserve inventory | An item is out of stock | The customer waits for an order that will never arrive |
| 2. Authorize payment | The card is declined | Stock stays reserved, so nobody else can buy it |
| 3. Ship order | The carrier rejects the address | Money stays on hold for goods that are not coming |
| 4. Capture payment | The payment service is down | Goods are shipped but never paid for |
| 5. Notify customer | The email service is down | The customer does not know what happened |

### What it takes to solve this yourself

- Save progress after every step
- Find unfinished orders and resume them
- Retry failed calls without repeating successful ones
- Undo earlier steps when an order cannot continue

None of this is business logic, but all of it has to be written, tested and operated.

### Steps that run again

Temporal saves each step as it completes. A step that finished but was not yet saved at the time of a crash will run again. All calls to other services must therefore be safe to repeat (idempotent).

## 2. Order flow

A temporary error, such as a service being down, is retried at every step until it works. The three dotted lines show this for the steps that have no undo: capturing payment and the two customer notifications.

```mermaid
flowchart TD
    orderPlaced([Order placed]) --> reserveInventory[Reserve inventory]
    reserveInventory -->|out of stock| notifyNotCompleted[Notify customer:<br/>order not completed]
    reserveInventory -->|reserved| authorizePayment[Authorize payment]
    authorizePayment -->|card declined| releaseInventory[Release inventory]
    authorizePayment -->|authorized| cancellationWindow[Wait 15 seconds<br/>for cancellation]
    cancellationWindow -->|cancelled| releaseHold[Release payment hold]
    cancellationWindow -->|not cancelled| shipOrder[Ship order]
    releaseHold --> releaseInventory
    releaseInventory --> notifyNotCompleted
    notifyNotCompleted --> notCompleted([Rejected or Cancelled])
    shipOrder -->|cannot be shipped| releaseHold
    shipOrder -->|shipped| capturePayment[Capture payment]
    capturePayment --> notifyCustomer[Notify customer]
    notifyCustomer --> completed([Completed])
    capturePayment -.->|service down, retry| capturePayment
    notifyCustomer -.->|service down, retry| notifyCustomer
    notifyNotCompleted -.->|service down, retry| notifyNotCompleted
```

The order is completed when it has shipped and the customer is notified.

## 3. Functional requirements

| ID | Requirement |
|---|---|
| F1 | Place an order with one or more items, which ship together or not at all |
| F2 | Reserve inventory before authorizing payment |
| F3 | Authorize payment before shipping and capture it only after the order ships |
| F4 | Undo completed steps when the order cannot proceed (saga) |
| F5 | Wait 15 seconds before shipping so the customer can cancel, and reject cancellation once shipping starts |
| F6 | Show the current order status |
| F7 | Notify the customer of the outcome: completed, rejected or cancelled |

## 4. Failure handling

| Situation | Behavior |
|---|---|
| Temporary service error or timeout | Retry with backoff |
| Card declined or out of stock | No retry, release anything already reserved and reject the order |
| The order cannot be shipped, for example because the carrier rejects the address | No retry, release the payment hold and the inventory |
| Capture fails after shipping | Keep retrying, never undo the shipment |
| Notification fails | Keep retrying, never undo the order |
| Undo step fails | Keep retrying until it succeeds |

## 5. Demo scenarios

Each can be run from the web page or from the terminal. The crash is done by stopping the order service in its terminal.

1. Happy path
2. Item out of stock
3. Card declined
4. The order cannot be shipped
5. Payment service is down for a few seconds, then recovers
6. Customer cancels before shipping
7. Order service is stopped mid-order and restarted (from the terminal)

## 6. Scope

**In scope**
- Python, using the Temporal Python SDK
- A local Temporal development server and its web UI
- One minimal web page to place orders, choose a scenario, view status and cancel
- A terminal command that places an order, with or without a problem to simulate
- Mocked inventory, payment, shipping and notification services
- Automated tests for each scenario, including stopping and restarting the order service
- A README with diagrams and a demo script

**Out of scope**
- Product catalog, cart, accounts and authentication
- Real payment, shipping or email providers
- Delivery tracking, returns and refunds
- Manual order approval
- Production deployment

## 7. Success criteria

- An engineer can run the demo locally by following the README
- Each scenario is visible on the web page and in the Temporal event history
- The diagrams explain the problem and the solution without reading the code
