"""Task C5: the late rate a monitor would see each week, by the week the promise ran out.

An order counts as late as soon as its promised day has passed without a delivery, so there is no need to wait for it to arrive.
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from delivery_promise import pipeline as P  # noqa: E402

LIMIT, MIN_ORDERS = 0.08, 500  # ADR 0003: above 8% for two weeks in a row; tiny weeks are skipped

cfg = P.load_config()
r = P.run(cfg)
week = (r["te"].pday + pd.to_timedelta(r["promise"], unit="D")).dt.to_period("W").dt.end_time.dt.date
table = pd.DataFrame({"week_ending": week.values, "late": r["y_te"] > r["promise"]}).groupby("week_ending").late.agg(["size", "mean"])
table.columns = ["promises_due", "late"]
table = table[table.promises_due >= MIN_ORDERS]
table["alert"] = (table.late > LIMIT) & (table.late.shift() > LIMIT)
table.round(4).to_csv(ROOT / "reports" / "weekly_late.csv")
print(table.round(3).to_string())
