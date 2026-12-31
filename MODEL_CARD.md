# Model card: delivery-promise (Task 11)

**Registry:** MLflow model `delivery-promise`. The model is the same in both releases below. Only the buffer changes.

| | Alias | Buffer | Status |
|---|---|---|---|
| Version 1, run `59d7ac2f368d4f719532dbfec6b77c18`, commit `07ae1a5` | `champion` | +14.5 days (8% tolerance) | Fails the new gate: its promise is longer than today's (ADR 0005) |
| Newest version, see `reports/registry.txt` | `candidate` | +9 days (lowest cost, ADR 0004) | Passes the gate. Becomes `champion` when the board signs off |

## Intended use
Shows one estimated delivery date at checkout (`POST /promise`): the model's median delivery day plus a buffer.
Online, while the customer waits. Not for refunds, seller penalties or carrier contracts.
Out of scope: orders after June 2018, cancelled orders, any decision about an individual customer.

## Data
Olist public dataset (Kaggle, CC BY-NC-SA 4.0, teaching use only). Purchases Jan 2017 to Jun 2018, 85,251 orders.
Training Jan to Nov 2017 (38,757 orders, 859 still undelivered at the cut, kept with their age as a lower bound);
buffer chosen on Dec 2017; frozen holdout Feb to Jun 2018 (33,687 orders, SHA-256 `f53d0ad2…`).
Customer IDs are keyed-hashed; review text is never stored. State, timestamps and basket still allow re-identification.
31 features known at checkout. The legacy estimate is a benchmark, not a feature.

## Metrics (frozen holdout)
| | Legacy estimate | Candidate, +9 days | Champion, +14.5 days |
|---|---|---|---|
| Mean promise | 24.7 days | 23.4 days | 28.8 days |
| Late or never delivered | 10.6% | 9.2% | 5.6% |
| Late in the North | 20.1% | 25.5% | 17.2% |
| Days saved at the legacy's late rate | n/a | 2.39 (95% 2.33–2.91) | same model |
| MAE | n/a | 5.62 days (route table 5.66) | same model |

## Limitations
- With the +9 day buffer, **the North gets more late orders than today**, so it keeps the legacy date for now (ADR 0006).
- The buffer depends on two assumed prices, R$30 for a late order and R$0.50 for a day of promise. Neither was measured.
- Late rate by month swings from 16.6% (March) to 2.6% (June) at +9 days.
- Order status is a snapshot. Orders cancelled later are left out of a seller's history, which checkout could not know.
- The distribution of platform order volumes (`platform_orders_7d`) shifted substantially during 2018. Values stayed within the training range, but typical 2018 weeks were as busy as only the busiest training weeks, so the model may read normal 2018 volume as a peak.
- MAE cannot separate the model from a route lookup table (difference 0.04 days, 95% −0.002 to 0.082).
- A random split flatters the model: MAE 4.59 against 5.62 on the same Feb to Jun months.

## Monitoring
Daily PSI on predicted days (alert above 0.5 for a month); weekly partial-label late rate (alert above 8% for two
weeks); monthly refit; see `docs/decisions/0003-monitoring-and-champion.md`. At +9 days that alert would have run from the week
ending 11 March to 29 April 2018 (`reports/weekly_late.csv`).

## If an alert fires (on-call)
| Alert | What to check first | Roll back when | Who to notify |
|---|---|---|---|
| PSI on predicted days above 0.5 for a month | Which inputs moved (`reports/drift_by_month.csv`: category, seller state, dist_km); missing seller or route history in new orders | The shift comes from a pipeline bug, or the outcome alert is also firing | Project lead, same day |
| Partial-label late rate above 8% for two weeks | Late rate by route class and customer state; a carrier or region problem, not the model | Late rate above the legacy's: move `champion` to `previous`, or switch checkout to the legacy estimate | Project lead and the board owner of the buffer |
| Service errors or no response (`/metrics`) | Container logs and the last deploy | At once: checkout already falls back to the legacy estimate | Project lead |

Never change the buffer during an incident: that needs the board's sign-off (ADR 0003).

## Rollback
`python scripts/registry.py rollback <version>` moves `champion` and tags the version with the time; the old
champion becomes `previous`. If the service fails, checkout falls back to the legacy estimate.

## Owner and sign-off
Model and gate: Nathan Muscat (project lead). Late-rate tolerance and buffer: the board (ADR, C3).
