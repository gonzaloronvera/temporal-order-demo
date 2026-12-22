# Order Fulfillment Demo: Development Plan

Status: approved

This plan builds the [design](design.md) in five milestones. Each one adds something you can run and check.

## How we work

1. Build one milestone, with its tests, directly on `main`.
2. You try it and give feedback.
3. When you are happy, we commit and push it.

## Milestones

| Milestone | What we add | How you check it |
|---|---|---|
| 1. Happy path | The five steps work | Start an order and watch it complete |
| 2. Failures | Retries and undo | Run each failure and see what gets undone |
| 3. Cancel and status | The 15-second wait | Cancel an order while it waits |
| 4. Web page | A page for the demo | Run the scenarios from your browser |
| 5. README | Instructions and demo script | Follow them from a fresh copy |

### 1. Happy path

- [x] Set up the Python project
- [x] Describe an order and its items
- [x] Write the five fake activities
- [x] Write the workflow and the order service
- [x] Test that an order completes

**Done when:** you can start an order from the terminal and see all five steps in Temporal's web UI.

### 2. Failures

- [x] Add the "simulate a problem" choice to an order
- [x] Make out of stock, card declined and cannot be shipped permanent failures
- [x] Undo earlier steps after a permanent failure
- [x] Use Temporal's default retry settings
- [x] Test each failure, including the payment service being down

**Done when:** every failure ends as described in the design.

### 3. Cancel and status

- [x] Add the 15-second wait
- [x] Add cancel and reject it once shipping starts
- [x] Add the order status
- [x] Test cancelling in time and too late

**Done when:** you can cancel an order, and you can stop and restart the order service without repeating steps.

### 4. Web page

- [x] Build the web server
- [x] Build the page: place an order, choose a problem, see the status, cancel
- [x] Show a clear message when the order service is stopped

**Done when:** all scenarios work from the page. Stopping the order service is still done from the terminal.

### 5. README

- [x] Explain the problem and the solution, with the diagrams
- [x] Write the setup steps
- [x] Write the demo script
- [x] Choose a license: none for now, so others have no right to reuse the code

**Done when:** the demo runs from a fresh copy by following only the README.
