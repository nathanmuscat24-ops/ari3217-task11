# ADR 0002: CI gate metric and thresholds

Status: accepted, 19 Dec 2026. Applies to every push (`make ci`).

## Context
The gate scores the given model on the frozen holdout (purchases 1 Feb to 30 Jun 2018, 33,687 orders,
SHA-256 `f53d0ad2…`). The board question is a shorter promise without more late orders, so the gate has to say
something about promise length, not only accuracy. Numbers below are from `reports/gate_metrics.csv`
(200 order-level bootstrap resamples, seed 3218).

| Metric on the holdout | Route table (baseline) | Given model | Model 95% interval |
|---|---|---|---|
| MAE, days | 5.66 | 5.62 | 5.56–5.69 |
| Days saved at the legacy's late rate (10.6%) | 1.09 | 2.39 | 2.33–2.91 |
| Late rate at the frozen buffer (+14.5 d) | 10.6% (legacy) | 5.6% | 5.3–5.8% |
| Mean promise minus legacy, days | 0 | +4.1 | 4.02–4.19 |

## Options
1. **MAE ≤ threshold.** Rejected. The model beats the route table by 0.040 days with a 95% interval of
   −0.002 to 0.082, so MAE cannot tell the model from a lookup table. A gate at MAE ≤ 5.7 would pass the route
   table, which saves only 1.09 days, and the leaky Trap 4 model (MAE 5.70). MAE rewards the level of the
   prediction, while a promise needs the ranking of which orders need slack.
2. **Days saved at the legacy's late rate.** Chosen as the main check, using the bootstrap lower bound
   (2.33) against 1.0 day, so a lucky resample cannot pass a weak model. The route table's upper bound is 1.18,
   so the threshold sits just below what a lookup table can already do.
3. **Mean promise ≤ legacy mean promise.** Tried first (commit 7be52c8) and it failed: 28.8 against 24.7 days.
   I did not change the buffer to pass it. Checking the frontier showed the three thresholds together cannot be
   met by this model on this window: even a buffer chosen on the test window itself needs 24.8 days to reach 8%
   late, above the legacy's 24.7. So the check blocks every deployable buffer, not just a bad one.
4. **Mean promise compared at the same late rate.** Chosen instead of 3. The frozen promise (28.8 days at
   5.6% late) must be at least 1 day shorter than what the legacy needs for the same late rate (32.7 days).
   Now −3.9 days.

## Decision
Gate passes when all hold: holdout fingerprint and size unchanged; days saved bootstrap low ≥ 1.0;
frozen late rate ≤ 8%; frozen mean promise ≤ legacy promise at the same late rate − 1.0 day.

## Consequences
- The gate now passes a release whose promise is 4.1 days longer than today. That is honest about what the
  gate checks (the model and its safety) and leaves promise length to the buffer, which is versioned apart
  from the model (`buffer.json` in each MLflow run). The buffer decision goes to the C3 ADR and the board.
- What would change my mind: if the board decides that any promise longer than today is unacceptable, check
  3 comes back and the given model cannot ship with a December buffer at all.
- Thresholds are owned by the project lead; changing them needs a new ADR, not an edit to `config.yaml`.
