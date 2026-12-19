# ADR 0003: Monitoring alerts, retraining trigger and who moves the champion alias

Status: accepted, 19 Dec 2026. Evidence: `reports/drift_by_month.csv`, `reports/drift.png`
(PSI against Jan to Nov 2017 training orders, frozen model v1 with its +14.5 day buffer).

## What the months show
| Month | PSI predicted days | PSI category | PSI platform volume | Frozen late (final) | Frozen late (partial, +14 d) |
|---|---|---|---|---|---|
| Feb 2018 | 0.52 | 0.21 | 12.4 | 9.1% | 5.0% |
| Mar 2018 | 0.57 | 0.14 | 12.4 | 10.0% | 9.6% |
| Apr 2018 | 0.44 | 0.20 | 12.4 | 3.7% | 3.1% |
| Jun 2018 | 0.27 | 0.30 | 5.6 | 1.8% | 1.8% |

- The only months over the 8% ceiling (Feb, Mar) are the only ones with PSI on predicted days above 0.5.
- Category PSI rises to 0.30 by June while the late rate falls to 1.8%: the notebook's 0.25 alert would fire in May
  and June, the two safest months.
- Platform volume PSI is 5.5 to 12.4 every month: a feature artefact (a 1,600-order week only happened in Black Friday
  2017 training data). It cannot be an alert on the training reference.
- dist_km PSI stays at or under 0.03 and seller state under 0.11.

## Decision
- **Alert (inputs, daily):** PSI of the model's predicted days against the training months above **0.5** for a
  full calendar month. Category and seller state are logged but not paged. Platform volume is compared with the
  previous 8 weeks, not with training.
- **Alert (outcome, weekly):** partial-label late rate above **8%** for two weeks in a row. An order past its
  promise and undelivered already counts as late.
- **Retraining trigger:** monthly refit with labels as of the refit day (censoring rule), plus an early refit
  when either alert holds for two weeks. A new buffer is chosen on the newest matured month and goes through the
  gate before it is used.
- **Champion alias:** only the project lead moves `champion`, and only to a version whose commit passed `make ci`.
  The on-call engineer may roll back to `previous` without approval and must log the reason as a tag on the version.
  The buffer is a business decision: changing it needs the board's sign-off (ADR, C3).

## What this plan would have missed
February: the partial-label late rate 14 days after month end was 5.0%, final was 9.1%. The slow parcels were
still on the road, so the outcome alert would have stayed quiet. Only the input alert (PSI 0.52) fired that month.
Seven months is too few to trust the 0.5 threshold; it should be rechecked once a year of post-cut data exists.
