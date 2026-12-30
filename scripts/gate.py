"""CI gate on the frozen holdout. Exit 1 if the holdout fingerprint changed or any threshold fails.

python scripts/gate.py                            # the buffer rule in config.yaml
python scripts/gate.py --buffer-rule tolerance    # the old +14.5 day buffer, which must fail
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from delivery_promise import pipeline as P  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--buffer-rule", choices=["cost", "tolerance"])
args = ap.parse_args()
cfg = P.load_config()
if args.buffer_rule:
    cfg["buffer_rule"] = args.buffer_rule
g = cfg["gate"]
r = P.run(cfg)
m = P.holdout_metrics(r, g["bootstrap_resamples"])
sha = P.holdout_sha256(r["te"], r["y_te"])
checks = {
    "holdout fingerprint unchanged": (sha == cfg["holdout"]["sha256"], f"{sha[:16]}… vs config {str(cfg['holdout']['sha256'])[:16]}…"),
    "holdout size": (len(r["te"]) == cfg["holdout"]["orders"], f"{len(r['te']):,} orders"),
    "days saved, bootstrap low >= min": (m["days_saved_ci_model"][0] >= g["min_days_saved_ci_low"],
                                         f"{m['days_saved_model']:.2f} (95% {m['days_saved_ci_model'][0]:.2f}–{m['days_saved_ci_model'][1]:.2f}) vs {g['min_days_saved_ci_low']}"),
    "frozen late rate vs legacy <= max": (m["late_frozen"] - m["late_legacy"] <= g["max_late_vs_legacy"],
                                          f"{m['late_frozen']:.1%} vs legacy {m['late_legacy']:.1%}"),
}
if g.get("max_promise_gap_same_late") is not None:
    # promise length compared at equal late rate: what the legacy needs to be as safe as the frozen promise
    leg_same = P.promise_at(r["y_te"], r["legacy"], m["late_frozen"])
    gap = m["promise_frozen"] - leg_same
    checks["mean promise vs legacy at same late rate <= max"] = (gap <= g["max_promise_gap_same_late"],
        f"{m['promise_frozen']:.1f} vs legacy {leg_same:.1f} days at {m['late_frozen']:.1%} late ({gap:+.1f})")
if g.get("max_mean_promise_vs_legacy") is not None:
    gap = m["promise_frozen"] - m["promise_legacy"]
    checks["mean promise vs legacy <= max"] = (gap <= g["max_mean_promise_vs_legacy"],
                                                f"{m['promise_frozen']:.1f} vs legacy {m['promise_legacy']:.1f} days ({gap:+.1f})")
(ROOT / "reports").mkdir(exist_ok=True)
if not args.buffer_rule:  # a what-if run must not replace the real report
    json.dump({k: {"pass": bool(ok), "detail": d} for k, (ok, d) in checks.items()}, open(ROOT / "reports" / "gate.json", "w"), indent=1)
for k, (ok, d) in checks.items():
    print(f"{'PASS' if ok else 'FAIL'}  {k}: {d}")
if not all(ok for ok, _ in checks.values()):
    print("GATE FAILED"); sys.exit(1)
print("GATE PASSED")
