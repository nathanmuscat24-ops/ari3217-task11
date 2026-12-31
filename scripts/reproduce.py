"""Task C2: does the packaged code give the notebook's numbers? Exit 1 if any is outside its tolerance.

It uses the notebook's own buffer rule (8% tolerance), not the cost rule from ADR 0004.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from delivery_promise import pipeline as P  # noqa: E402

cfg = P.load_config() | {"buffer_rule": "tolerance"}
r = P.run(cfg)
m = P.holdout_metrics(r)
censored = int((r["tr"].delivered >= r["cut"]).sum() + r["tr"].delivered.isna().sum())
low, high = m["days_saved_ci_model"]
# name, notebook, ours, tolerance: counts must match exactly, the rest to the notebook's rounding
checks = [
    ("features", 31, len(P.FEATURES), 0),
    ("training orders", 38757, len(r["tr"]), 0),
    ("censored at the cut", 859, censored, 0),
    ("validation orders", 5620, len(r["va"]), 0),
    ("test orders", 33687, len(r["te"]), 0),
    ("validation MAE", 5.08, m["valid_mae"], 0.02),
    ("test MAE", 5.62, m["mae_model"], 0.02),
    ("buffer (days)", 14.5, m["buffer_days"], 0),
    ("late rate, frozen buffer", 0.056, m["late_frozen"], 0.001),
    ("mean promise (days)", 28.8, m["promise_frozen"], 0.1),
    ("legacy late rate", 0.106, m["late_legacy"], 0.001),
    ("days saved", 2.39, m["days_saved_model"], 0.02),
    ("days saved, low", 2.33, low, 0.05),
    ("days saved, high", 2.91, high, 0.05),
]
table = pd.DataFrame(checks, columns=["number", "notebook", "ours", "tolerance"])
table["ok"] = np.abs(table.ours - table.notebook) <= table.tolerance + 1e-9
table.round(4).to_csv(ROOT / "reports" / "reproduction.csv", index=False)
print(table.round(3).to_string(index=False))
sys.exit(0 if table.ok.all() else 1)
