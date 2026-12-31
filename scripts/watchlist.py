"""Task E4: which placed orders to warn customers about, and how many a day.

The wait is chosen on December 2017 and checked on February to June 2018.
Run: python scripts/watchlist.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from delivery_promise import pipeline as P  # noqa: E402
from delivery_promise.watchlist import choose_wait, daily_contacts, flag_day  # noqa: E402

CAPACITIES = [35, 50, 75]  # contacts a day


def main():
    cfg = P.load_config()
    r = P.run(cfg)
    december = np.ceil(r["p_va"] + r["buffer"])
    late = r["y_te"] > r["promise"]
    rows = []
    for capacity in CAPACITIES:
        wait = choose_wait(r["p_va"], december, r["y_va"], 31, capacity)
        orders = pd.DataFrame({"bought": r["te"].pday.values, "flag": flag_day(r["p_te"], r["promise"], wait),
                               "promise": r["promise"], "actual": r["y_te"]})
        contacted = daily_contacts(orders, capacity)
        listed = (orders.actual >= orders.flag).values
        told = orders.index.isin(contacted.index)
        left = orders.promise[contacted.index] - (contacted - orders.bought[contacted.index]).dt.days
        per_day = contacted.value_counts()
        rows.append({"capacity": capacity, "wait_days": wait, "listed": listed.sum(), "contacted": told.sum(),
                     "median_a_day": per_day.median(), "full_days": (per_day == capacity).mean(),
                     "late_if_contacted": late[told].mean(), "late_overall": late.mean(),
                     "late_orders_warned": told[late].mean(), "median_days_notice": left.median()})
    table = pd.DataFrame(rows)
    table.round(4).to_csv(ROOT / "reports" / "watchlist.csv", index=False)
    print(table.round(3).T.to_string(header=False))


if __name__ == "__main__":
    main()
