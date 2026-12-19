"""Score the given model on a random 70/30 split and on the forward split; log both to MLflow."""
import subprocess
import sys
from pathlib import Path

import mlflow
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from delivery_promise import pipeline as P  # noqa: E402

cfg = P.load_config()
r = P.run(cfg)
o, end = r["o"], r["extract_end"]
commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
mlflow.set_tracking_uri(f"sqlite:///{ROOT / 'mlflow.db'}")
mlflow.set_experiment("task11-delivery-promise")
rows = []

# forward: the notebook split (train Jan-Nov 2017 with labels as of the cut, holdout Feb-Jun 2018)
fwd = {"split": "forward", "train_orders": len(r["tr"]), "test_orders": len(r["te"]),
       "mae": P.mae(r["y_te"], r["p_te"]), "days_saved": P.saved(r["y_te"], r["p_te"], r["legacy"]),
       "legacy_late": float((r["y_te"] > r["legacy"]).mean())}

# random: shuffle the whole window 70/30, final labels, never-delivered set to 120 days (Trap 3)
rng = np.random.default_rng(cfg["seed"])
y_all = P.days_asof(o, end)
is_tr = rng.random(len(o)) < 0.7
m_rand = P.fit(P.FEATURES, o[is_tr], np.where(np.isfinite(y_all), y_all, 120)[is_tr], cfg)
p_rand = m_rand.predict(o.loc[~is_tr, P.FEATURES])
y_rt, leg_rt = y_all[~is_tr], o.legacy_promise.values[~is_tr].astype(float)
rnd = {"split": "random 70/30", "train_orders": int(is_tr.sum()), "test_orders": int((~is_tr).sum()),
       "mae": P.mae(y_rt, p_rand), "days_saved": P.saved(y_rt, p_rand, leg_rt), "legacy_late": float((y_rt > leg_rt).mean())}

# random split restricted to the forward holdout's months: isolates the split from the test set
hold = (o.purchased >= cfg["holdout"]["start"]).values & ~is_tr
rnd_h = {"split": "random 70/30, scored on Feb-Jun 2018 only", "train_orders": int(is_tr.sum()), "test_orders": int(hold.sum()),
         "mae": P.mae(y_all[hold], m_rand.predict(o.loc[hold, P.FEATURES])),
         "days_saved": P.saved(y_all[hold], m_rand.predict(o.loc[hold, P.FEATURES]), o.legacy_promise.values[hold].astype(float)),
         "legacy_late": float((y_all[hold] > o.legacy_promise.values[hold]).mean())}

for row in [rnd, rnd_h, fwd]:
    with mlflow.start_run(run_name=f"split: {row['split']}") as run:
        mlflow.set_tags({"git_commit": commit, "split": row["split"],
                         "holdout_sha256": P.holdout_sha256(r["te"], r["y_te"]), "data_sha256": P.data_fingerprint(P.data_dir())})
        mlflow.log_params({"seed": cfg["seed"], "train_orders": row["train_orders"], "test_orders": row["test_orders"]})
        mlflow.log_metrics({"mae": row["mae"], "days_saved": row["days_saved"], "legacy_late": row["legacy_late"]})
        row["run_id"] = run.info.run_id
        rows.append(row)
df = pd.DataFrame(rows)
(ROOT / "reports").mkdir(exist_ok=True)
df.to_csv(ROOT / "reports" / "splits.csv", index=False)
print(df.to_string(index=False))
