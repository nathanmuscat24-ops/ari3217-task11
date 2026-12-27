"""Does knowing the regions help? Same orders, model and settings each time, only the input columns change."""

import subprocess
import sys
from pathlib import Path

import mlflow
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from delivery_promise import pipeline as P  # noqa: E402
from delivery_promise.knowledge import KG_DIR, PREFIXES, build_graph, fingerprint, load_source  # noqa: E402

REGIONS = ["seller_state", "seller_region", "customer_region", "route_class"]
COORDINATES = ["dist_km", "s_lat", "s_lng"]
VARIANTS = {
    "baseline (order only)": P.ORDER,
    "+ states and regions": P.ORDER + REGIONS,
    "+ coordinates": P.ORDER + REGIONS + COORDINATES,
    "+ route history": P.FEATURES,
}


def git(*command):
    return subprocess.run(["git", *command], capture_output=True, text=True, cwd=ROOT).stdout.strip()


if git("status", "--porcelain", "--untracked-files=no"):
    sys.exit("Commit your changes first, so the runs can be traced to a commit.")
commit = git("rev-parse", "--short", "HEAD")

cfg = P.load_config()
raw = P.load_olist()
orders = P.build_frame(raw, cfg)
graph = build_graph(*load_source())


# take the states and regions from the graph instead of the lookup table
def pairs(query):
    return {str(a).split("/")[-1]: str(b).split("/")[-1] for a, b in graph.query(query, initNs=PREFIXES)}


region_of = pairs("SELECT ?s ?n WHERE { ?s a ol:State ; schema:containedInPlace/schema:name ?n }")
state_of = pairs("SELECT ?s ?t WHERE { ?s ol:declaredState ?t }")
customer_state = orders.customer_state.astype(str)
new = pd.DataFrame({"seller_state": orders.seller_id.map(state_of).fillna("??")})
new["seller_region"] = new.seller_state.map(region_of).fillna("unknown")
new["customer_region"] = customer_state.map(region_of)
new["route_class"] = np.select(
    [new.seller_state == customer_state, new.seller_region == new.customer_region],
    ["same state", "same region"], "inter-region")
for column in REGIONS:
    print(f"{column}: graph and lookup table agree on {(new[column] == orders[column].astype(str)).mean():.2%} of orders")
    orders[column] = pd.Categorical(new[column], categories=sorted(new[column].dropna().unique()))

# the same split and frozen holdout as Entry 2
train = orders[orders.purchased < cfg["train_end"]]
valid = orders[(orders.purchased >= cfg["train_end"]) & (orders.purchased < cfg["valid_end"])]
test = P.holdout_frame(orders, cfg)
y_train, y_valid = P.train_target(train, cfg["cut"]), P.days_asof(valid, cfg["cut"])
y_test = P.days_asof(test, P.extract_end(raw))
legacy = test.legacy_promise.values.astype(float)
holdout = P.holdout_sha256(test, y_test)
if holdout != cfg["holdout"]["sha256"]:
    sys.exit("FAIL: this is not the frozen holdout")

mlflow.set_tracking_uri(f"sqlite:///{ROOT / 'mlflow.db'}")
mlflow.set_experiment("task11-knowledge")
results = []
for name, columns in VARIANTS.items():
    for seed in range(cfg["seed"], cfg["seed"] + 5):
        with mlflow.start_run(run_name=f"{name} seed {seed}") as run:
            model = P.fit(columns, train, y_train, cfg | {"seed": seed})
            predicted = model.predict(test[columns])
            promise = np.ceil(predicted + P.buffer_for(y_valid, model.predict(valid[columns]), cfg["max_late_rate"]))
            metrics = {"mae": P.mae(y_test, predicted), "days_saved": P.saved(y_test, predicted, legacy),
                       "late_rate": float((y_test > promise).mean())}
            mlflow.log_params({"variant": name, "seed": seed, "n_features": len(columns)})
            mlflow.log_metrics(metrics)
            mlflow.set_tags({"git_commit": commit, "holdout_sha256": holdout, "kg_sha256": fingerprint(graph),
                             "kg_version": (KG_DIR / "VERSION").read_text().strip()})
            results.append({"commit": commit, "variant": name, "seed": seed, "run_id": run.info.run_id, **metrics})

results = pd.DataFrame(results)
results.to_csv(ROOT / "reports" / "knowledge_runs.csv", index=False)
print(results.groupby("variant", sort=False)[["mae", "days_saved", "late_rate"]].mean().round(3).to_string())
print(results.pivot(index="seed", columns="variant", values="days_saved")[list(VARIANTS)].round(2).to_string())
