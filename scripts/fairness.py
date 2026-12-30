"""Task E2: promise length and late rate by customer region, Olist's date against ours, on the frozen holdout.

Run: python scripts/fairness.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from delivery_promise import pipeline as P  # noqa: E402

SMALL = 500  # fewer December orders than this is too few to choose a buffer on


def late_range(late, seed):
    """95% bootstrap range of a late rate."""
    rng = np.random.default_rng(seed)
    return np.percentile([late[rng.integers(0, len(late), len(late))].mean() for _ in range(500)], [2.5, 97.5])


def main():
    cfg = P.load_config()
    r = P.run(cfg)
    test, december, y = r["te"], r["va"], r["y_te"]
    region, region_dec = test.customer_region.astype(str).values, december.customer_region.astype(str).values
    policies = {"legacy date": r["legacy"], "one national buffer": r["promise"]}

    # the same cost rule, but with one buffer for each region
    per_region, buffers = np.zeros(len(test)), {}
    for name in np.unique(region):
        dec = region_dec == name
        buffers[name] = P.choose_buffer(r["y_va"][dec], r["p_va"][dec], cfg)
        per_region[region == name] = np.ceil(r["p_te"][region == name] + buffers[name])
    policies["one buffer per region"] = per_region

    rows = []
    for policy, promise in policies.items():
        for name in ["Brazil", *sorted(buffers)]:
            here = np.ones(len(test), bool) if name == "Brazil" else region == name
            late = y[here] > promise[here]
            low, high = late_range(late, cfg["seed"])
            rows.append({"policy": policy, "region": name, "orders": here.sum(), "median_delivery": np.median(y[here]),
                         "buffer": {"legacy date": np.nan, "one national buffer": r["buffer"]}.get(policy, buffers.get(name, np.nan)),
                         "mean_promise": promise[here].mean(), "late": late.mean(), "late_low": low, "late_high": high,
                         "december_orders": len(december) if name == "Brazil" else (region_dec == name).sum()})
    table = pd.DataFrame(rows)
    table.round(4).to_csv(ROOT / "reports" / "fairness.csv", index=False)
    print(table.round(3).to_string(index=False))
    small = [n for n in buffers if (region_dec == n).sum() < SMALL]
    print(f"\nToo few December orders to trust their own buffer: {', '.join(small) or 'none'}")


if __name__ == "__main__":
    main()
