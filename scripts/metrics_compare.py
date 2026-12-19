"""Candidate gate metrics on the frozen holdout, with the route-table baseline and bootstrap 95% intervals."""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from delivery_promise import pipeline as P  # noqa: E402

cfg = P.load_config()
r = P.run(cfg)
m = P.holdout_metrics(r, 200)
f = lambda lo_hi, fmt="{:.2f}": f"{fmt.format(lo_hi[0])}–{fmt.format(lo_hi[1])}"  # noqa: E731
rows = [
    ["MAE (days), lower is better", f"{m['mae_route']:.2f}", f"{m['mae_model']:.2f}", f(m["mae_ci_model"]),
     f"model beats route table by {m['mae_route']-m['mae_model']:.3f} (95% {f(m['mae_diff_ci'], '{:.3f}')})"],
    ["Days saved at legacy late rate", f"{m['days_saved_route']:.2f}", f"{m['days_saved_model']:.2f}", f(m["days_saved_ci_model"]),
     f"route table 95% {f(m['days_saved_ci_route'])}"],
    ["Late rate at frozen buffer", f"{m['late_legacy']:.1%} (legacy)", f"{m['late_frozen']:.1%}", f(m["late_frozen_ci"], "{:.1%}"), ""],
    ["Mean promise minus legacy (days)", "0.0 (legacy)", f"{m['promise_frozen']-m['promise_legacy']:+.1f}", f(m["promise_gap_ci"]), ""],
]
df = pd.DataFrame(rows, columns=["metric", "baseline", "given model", "model 95% interval", "note"])
df.to_csv(ROOT / "reports" / "gate_metrics.csv", index=False)
print(df.to_string(index=False))
print(f"buffer {r['buffer']:+.1f} days, holdout {len(r['te']):,} orders, sha256 {P.holdout_sha256(r['te'], r['y_te'])}")
