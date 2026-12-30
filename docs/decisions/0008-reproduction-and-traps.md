# ADR 0008: Reproducing the given model, and the four traps

Status: accepted, 30 Dec 2026

## Reproduction

`scripts/reproduce.py` retrains the model and compares 14 numbers with the course notebook. All 14 match (`reports/reproduction.csv`). Counts, such as 38,757 training orders, must match exactly. The rest must match to the notebook's own rounding, for example 0.02 days for MAE.

The model code is the notebook's. These things around it are different:

- Paths and settings come from `config/config.yaml`.
- The review text is dropped on loading. The notebook also counts phrases in it, which the model does not use.
- The buffer is now chosen by cost (ADR 0004). The reproduction switches back to the notebook's 8% rule.
- Library versions are pinned in `requirements.txt`.

## The traps

| Trap | Decision | Test |
|---|---|---|
| 1. The newest orders look fast because slow ones have not arrived | An undelivered order keeps its age as a lower bound, and the window stops at June 2018 | `test_features.py` |
| 2. Columns written after checkout | Only the columns in `FEATURES` are used, and the service refuses any other | `test_features.py`, `test_service.py`, `test_no_future.py` |
| 3. A random split mixes later months into training | Train on earlier months, test on later ones | `test_features.py` |
| 4. Olist's own date as a feature | Kept out, used only as the benchmark | `test_features.py` |

`test_no_future.py` hides every event after 1 March 2018 and checks that features of earlier orders do not change.

**Why trap 4 is a decision:** Olist's date is known at checkout, so using it would not be cheating. It is left out because the model did slightly worse with it in the notebook (MAE 5.70 against 5.62), and because it is the output this system replaces. Once live, the model would be learning from its own promises.

## Known gap

Order status is a snapshot from the end of the data. Orders that were cancelled later are missing from a seller's history, although checkout would not have known that. This is how the given notebook works, so it is recorded here and not changed.
