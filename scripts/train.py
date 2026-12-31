"""Train the given model on a window, score the frozen holdout and log everything to MLflow.

python scripts/train.py --name baseline                       # notebook window, seed 3217
python scripts/train.py --name seed-1 --seed 1                # same window, another seed
python scripts/train.py --name oct-buffer --valid-start 2017-10-01 --valid-end 2017-11-01 ...
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import mlflow
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from delivery_promise import pipeline as P  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--name", required=True)
ap.add_argument("--seed", type=int)
ap.add_argument("--train-end"); ap.add_argument("--valid-end"); ap.add_argument("--cut")
ap.add_argument("--register", action="store_true")
a = ap.parse_args()

cfg = P.load_config()
ts = lambda s: pd.Timestamp(s) if s else None  # noqa: E731
r = P.run(cfg, train_end=ts(a.train_end), valid_end=ts(a.valid_end), cut=ts(a.cut), seed=a.seed)
m = P.holdout_metrics(r, cfg["gate"]["bootstrap_resamples"])
h_sha = P.holdout_sha256(r["te"], r["y_te"])
commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip() or "uncommitted"
dirty = bool(subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True, cwd=ROOT).stdout.strip())

mlflow.set_tracking_uri(f"sqlite:///{ROOT / 'mlflow.db'}")
mlflow.set_experiment("task11-delivery-promise")
with mlflow.start_run(run_name=a.name) as run:
    mlflow.set_tags({"git_commit": commit, "git_dirty": str(dirty), "split": "forward",
                     "data_sha256": P.data_fingerprint(P.data_dir()), "holdout_sha256": h_sha,
                     "holdout_start": str(cfg["holdout"]["start"].date()), "censoring_rule": "undelivered at cut keeps its age as a lower bound"})
    mlflow.log_params({"seed": r["cfg"]["seed"], "train_end": r["train_end"].date(), "valid_end": r["valid_end"].date(),
                       "cut": r["cut"].date(), "eta_quantile": cfg["eta_quantile"], "buffer_rule": cfg["buffer_rule"], "buffer_days": r["buffer"],
                       "max_late_rate": cfg["max_late_rate"],
                       "cost_late_brl": cfg["cost_late_brl"], "value_per_day_brl": cfg["value_per_day_brl"],
                       "n_features": len(P.FEATURES), "train_orders": len(r["tr"]), "holdout_orders": len(r["te"]),
                       **{f"lgb_{k}": v for k, v in cfg["lgb_params"].items()}})
    flat = {k: v for k, v in m.items() if not isinstance(v, tuple)}
    for k, v in m.items():
        if isinstance(v, tuple):
            flat[k + "_lo"], flat[k + "_hi"] = v
    mlflow.log_metrics(flat)
    buffer_info = {"buffer_days": r["buffer"], "rule": cfg["buffer_rule"], "chosen_on": f"{r['train_end'].date()} to {r['valid_end'].date()}", "labels_as_of": str(r["cut"].date())}
    mlflow.log_dict(buffer_info, "buffer.json")
    mlflow.log_dict({"features": P.FEATURES, "categorical": P.CATEGORICAL}, "features.json")
    info = mlflow.lightgbm.log_model(r["model"].booster_, name="model",
                                     registered_model_name="delivery-promise" if a.register else None)
    out = {"run_id": run.info.run_id, "name": a.name, "commit": commit, "holdout_sha256": h_sha, **flat}
    (ROOT / "reports").mkdir(exist_ok=True)
    with open(ROOT / "reports" / "runs.jsonl", "a") as f:
        f.write(json.dumps(out, default=str) + "\n")
print(json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in out.items()}, indent=1))
