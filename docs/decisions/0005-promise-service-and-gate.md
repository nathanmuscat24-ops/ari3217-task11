# ADR 0005: The promise service and the new gate checks

Status: proposed, 30 Dec 2026. Replaces the late-rate threshold in ADR 0002. The rest of ADR 0002 stays.

## Context

The gate let through a release that promised 28.8 days, 4.1 days longer than today. It checked how good and how safe the model was, but not how long the promise was. The buffer also changed in ADR 0004, from +14.5 to +9 days.

## Decision on the gate

A release must be no worse than today's date on both things customers see:

| Check on the frozen holdout | +9 days (ADR 0004) | +14.5 days (old) |
|---|---|---|
| Late rate no higher than the legacy date's 10.6% | 9.2%, pass | 5.6%, pass |
| Mean promise no longer than the legacy date's 24.7 days | 23.4, pass | 28.8, **fail** |

`python scripts/gate.py --buffer-rule tolerance` reproduces the failing column. The other checks did not change.

These limits were set after seeing the holdout results, so they are not an independent test. That is why they are "no worse than today" and not numbers picked to fit. The late rate is higher than the 8% the board first assumed, so the board has to accept that.

## Decision on the service

- `POST /promise` returns a date, the number of days, and the versions of the model and the buffer. The two versions are separate because the board can change the buffer without a new model.
- It accepts only the 31 checkout features and the purchase date. Any other column is refused, so data from after the purchase cannot get in.
- Each promise is saved in Postgres with its versions, but without the order or customer. If the database is down, checkout still gets its answer.
- The model file is not in the repo. `make image` trains it and builds the container.
- CI builds the container and checks that 200 holdout orders get the same promise from the service as from the pipeline.

## Downside

- The service expects the features to be ready. In a real shop, something has to look up the seller and route history first.
- It answers one request at a time. That is enough to test it, but not for a busy checkout.
- A new model needs a new container.

## What would change this decision

If the board insists on 8% late, no buffer passes both checks with this model. Even a buffer chosen on the holdout itself needs 24.8 days.
