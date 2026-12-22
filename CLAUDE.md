# Temporal order demo

A demo that teaches engineers who are new to Temporal how a workflow survives failures, using an e-commerce order. Read [docs/requirements.md](docs/requirements.md), [docs/design.md](docs/design.md) and [docs/plan.md](docs/plan.md) before changing anything.

## Simplicity comes first

The code and documents must be as simple as they can be for someone learning Temporal.

- Call Temporal's API directly, such as `workflow.execute_activity`. Do not wrap it in helpers.
- Add a file, class, setting or dependency only when the current milestone needs it.
- Choose the option with fewer concepts when it is safe. For example, the activities are `async` so no thread pool is needed.
- Write plain code that is easy to read aloud. Avoid clever or terse code.
- In documents, explain the happy path before anything that can go wrong. Use full names in diagrams, such as `participant Customer`, not short aliases.

Before saying any work is done, reread every changed file and remove anything the demo does not need. Then report what you removed, and what you kept and why.

## How we work

- Plan and design before writing code. Keep the documents in step with the code.
- Work on `main`. Commit and push only when asked.
- Check every change end to end on a local Temporal server, not only with the tests. Render diagrams and look at them before handing them over.

## Commands

- Tests: `uv run pytest`
- Temporal server (version 1.11 or later): `temporal server start-dev`, with its web UI at http://localhost:8233
- Order service: `uv run python -m order_demo.worker`
- Web page: `uv run python -m order_demo.web`, then open http://localhost:8000
- Place an order: `uv run python -m order_demo.place_order`
- Simulate a problem: `uv run python -m order_demo.place_order "card declined"` (see `PROBLEMS` in `order_demo/models.py`)
- Cancel an order: `temporal workflow update execute -w order-1234 --name cancel_order`
- Check its status: `temporal workflow query -w order-1234 --name get_status`
