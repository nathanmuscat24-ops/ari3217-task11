"""Task C3: choose the safety buffer by cost instead of by a fixed late-rate tolerance.

Every buffer is chosen on December 2017 only. February to June 2018 is used afterwards to see how it did.
Run: python scripts/buffer_cost.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from delivery_promise import pipeline as P  # noqa: E402

TOLERANCES = [0.05, 0.06, 0.07, 0.08, 0.09, 0.10, 0.11, 0.12]
LATE_COSTS = [15, 30, 60, 90]           # R$ per late order
DAY_VALUES = [0.25, 0.50, 1.00, 2.00]   # R$ per day of promise, per order


def buffer_by_cost(y, predicted, late_cost, day_value):
    """The buffer with the lowest total cost: late orders plus the length of the promise.

    None means the prices make no sense together: days are so valuable that promising "today" always wins.
    """
    f = P.frontier(y, predicted)
    cost = late_cost * f.late + day_value * f.promise
    best = cost.idxmin()
    return None if best == 0 else float(f.offset[best])


def result(r, buffer, late_cost, day_value):
    """How a buffer does on Feb-Jun 2018, against the legacy date."""
    promise = np.ceil(r["p_te"] + buffer)
    late, legacy_late = (r["y_te"] > promise).mean(), (r["y_te"] > r["legacy"]).mean()
    value = 1000 * (day_value * (r["legacy"].mean() - promise.mean()) - late_cost * (late - legacy_late))
    return {"buffer": buffer, "late_dec": (r["y_va"] > np.ceil(r["p_va"] + buffer)).mean(),
            "late_test": late, "promise_test": promise.mean(), "value_per_1000": value}


def main():
    cfg = P.load_config()
    r = P.run(cfg)
    late_cost, day_value = cfg["cost_late_brl"], cfg["value_per_day_brl"]
    rows = []
    for t in TOLERANCES:
        b = P.buffer_for(r["y_va"], r["p_va"], t)
        rows.append({"rule": "tolerance", "max_late": t, "late_cost": late_cost, "day_value": day_value,
                     **result(r, b, late_cost, day_value)})
    for c in LATE_COSTS:
        for v in DAY_VALUES:
            b = buffer_by_cost(r["y_va"], r["p_va"], c, v)
            outcome = {} if b is None else result(r, b, c, v)
            rows.append({"rule": "cost", "late_cost": c, "day_value": v, **outcome})
    table = pd.DataFrame(rows)
    table.round(4).to_csv(ROOT / "reports" / "buffer_cost.csv", index=False)
    print(table.round(3).to_string(index=False))
    print("Empty rows: no sensible buffer at those prices.")
    print(f"legacy: {r['legacy'].mean():.1f} days, {(r['y_te'] > r['legacy']).mean():.1%} late")


if __name__ == "__main__":
    main()
