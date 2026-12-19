# Model card: delivery-promise (Task 11), registered version 1

**Registry:** MLflow model `delivery-promise`, version 1, alias `champion`, run `59d7ac2f368d4f719532dbfec6b77c18`,
commit `07ae1a5`. Buffer +14.5 days, versioned in the run's `buffer.json`.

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
| | Legacy estimate | Model + frozen buffer |
|---|---|---|
| Mean promise | 24.7 days | 28.8 days |
| Late or never delivered | 10.6% | 5.6% |
| Days saved at the legacy's late rate | n/a | 2.39 (95% 2.33–2.91) |
| MAE | n/a | 5.62 days (route table 5.66) |

## Limitations
- The frozen buffer makes the promise **4.1 days longer** than today. The model ranks orders better than the legacy,
  but December 2017 was a slow month, so the buffer is too large for spring 2018.
- Late rate by month swings from 10.0% (March) to 1.8% (June); two months broke the 8% ceiling.
- `platform_orders_7d` sat above its training range in every 2018 month; the model may read normal 2018 volume as a peak.
- MAE cannot separate the model from a route lookup table (difference 0.04 days, 95% −0.002 to 0.082).
- A random split flatters the model: MAE 4.59 against 5.62 on the same Feb to Jun months.

## Monitoring
Daily PSI on predicted days (alert above 0.5 for a month); weekly partial-label late rate (alert above 8% for two
weeks); monthly refit; see `docs/decisions/0003-monitoring-and-champion.md`.

## Rollback
`python scripts/registry.py rollback <version>` moves `champion` and tags the version with the time; the old
champion becomes `previous`. If the service fails, checkout falls back to the legacy estimate.

## Owner and sign-off
Model and gate: Nathan Muscat (project lead). Late-rate tolerance and buffer: the board (ADR, C3).
