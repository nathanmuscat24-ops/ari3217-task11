"""Task E1: does the place knowledge still help when the model is trained at other dates?

Three training cuts and three seeds, always scored on the same frozen holdout.
"""
import re
import subprocess
import sys
from pathlib import Path

import mlflow
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from delivery_promise import pipeline as P  # noqa: E402

REGIONS = ["seller_state", "seller_region", "customer_region", "route_class"]
VARIANTS = {"order only": P.ORDER, "+ states and regions": P.ORDER + REGIONS, "+ all place context": P.FEATURES}
CUTS = {"Oct 2017": ("2017-10-01", "2017-12-01"), "Nov 2017": ("2017-11-01", "2018-01-01"),
        "Dec 2017": ("2017-12-01", "2018-02-01")}  # training stops, labels known on


def source_commit():
    if (ROOT / ".git").exists():
        status = subprocess.check_output(
            ["git", "status", "--porcelain", "--untracked-files=no"], cwd=ROOT, text=True)
        if status.strip():
            sys.exit("Commit your changes first, so the runs can be traced to a commit.")
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    # GitHub's archive for a full commit SHA can also be used to reproduce the runs.
    commit = ROOT.name.rsplit("-", 1)[-1]
    if not re.fullmatch(r"[a-f0-9]{40}", commit):
        sys.exit("Run from a clean Git checkout or a GitHub archive for a full commit SHA.")
    return commit


commit = source_commit()
cfg = P.load_config()
raw = P.load_olist()
orders = P.build_frame(raw, cfg)
test = P.holdout_frame(orders, cfg)
y_test, legacy = P.days_asof(test, P.extract_end(raw)), test.legacy_promise.values.astype(float)
holdout = P.holdout_sha256(test, y_test)
if holdout != cfg["holdout"]["sha256"]:
    sys.exit("FAIL: this is not the frozen holdout")

mlflow.set_tracking_uri(f"sqlite:///{ROOT / 'mlflow.db'}")
mlflow.set_experiment("task11-knowledge-cuts")
rows = []
for cut, (stop, known) in CUTS.items():
    train = orders[orders.purchased < stop]
    y_train = P.train_target(train, pd.Timestamp(known))
    for name, columns in VARIANTS.items():
        for seed in range(cfg["seed"], cfg["seed"] + 3):
            with mlflow.start_run(run_name=f"{cut} {name} seed {seed}") as run:
                predicted = P.fit(columns, train, y_train, cfg | {"seed": seed}).predict(test[columns])
                metrics = {"mae": P.mae(y_test, predicted), "days_saved": P.saved(y_test, predicted, legacy)}
                mlflow.log_params({"training_stops": cut, "train_end": stop, "labels_known_on": known,
                                   "variant": name, "seed": seed, "train_orders": len(train),
                                   "n_features": len(columns)})
                mlflow.log_metrics(metrics)
                mlflow.set_tags({"git_commit": commit, "holdout_sha256": holdout})
                rows.append({"training_stops": cut, "variant": name, "seed": seed, "train_orders": len(train),
                             **metrics, "commit": commit, "run_id": run.info.run_id})
table = pd.DataFrame(rows)
table.round(4).to_csv(ROOT / "reports" / "knowledge_cuts.csv", index=False)
print(table.pivot_table(index="training_stops", columns="variant", values=["days_saved", "mae"], sort=False).round(2).to_string())
wide = table.pivot(index=["training_stops", "seed"], columns="variant", values="days_saved")
for name in list(VARIANTS)[1:]:
    print(f"{name}: more days saved than order only in {(wide[name] > wide['order only']).sum()} of {len(wide)} runs")
