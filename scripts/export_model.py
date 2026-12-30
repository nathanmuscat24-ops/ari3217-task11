"""Train the given model and save what the service needs in service/model (not committed).

Also saves 200 holdout orders with the promise the pipeline gives them, for scripts/replay.py.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from delivery_promise import pipeline as P  # noqa: E402

cfg = P.load_config()
r = P.run(cfg)
folder = ROOT / "service" / "model"
folder.mkdir(parents=True, exist_ok=True)
r["model"].booster_.save_model(str(folder / "delivery_model.txt"))
json.dump({"features": P.FEATURES, "categorical": P.CATEGORICAL, "buffer_days": r["buffer"],
           "buffer_version": f"{cfg['buffer_rule']}-{r['buffer']:g}d-{r['train_end']:%Y-%m}"},
          open(folder / "model_config.json", "w"), indent=1)

rows = r["te"].sample(200, random_state=cfg["seed"])
expected = r["promise"][r["te"].index.get_indexer(rows.index)]
orders = json.loads(rows[P.FEATURES].to_json(orient="records", double_precision=15))
for order, day in zip(orders, rows.pday):
    order["purchase_date"] = f"{day:%Y-%m-%d}"
json.dump({"orders": orders, "promise_days": [int(d) for d in expected]}, open(folder / "sample.json", "w"))
print(f"saved the model, the +{r['buffer']:g} day buffer and {len(orders)} sample orders in {folder}")
