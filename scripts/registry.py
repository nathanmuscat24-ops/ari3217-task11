"""Point the champion alias at a registered version, or show where it points.

python scripts/registry.py show
python scripts/registry.py champion 3        # promote version 3
python scripts/registry.py candidate         # mark the newest version as waiting for sign-off
python scripts/registry.py rollback 1        # move champion back to version 1, keeping a record
"""
import sys
from datetime import datetime, timezone
from pathlib import Path

import mlflow
from mlflow import MlflowClient

ROOT = Path(__file__).resolve().parents[1]
mlflow.set_tracking_uri(f"sqlite:///{ROOT / 'mlflow.db'}")
c, NAME = MlflowClient(), "delivery-promise"
cmd = sys.argv[1]
if cmd == "candidate":
    newest = max(c.search_model_versions(f"name='{NAME}'"), key=lambda m: int(m.version)).version
    c.set_registered_model_alias(NAME, "candidate", newest)
if cmd in ("champion", "rollback"):
    v = sys.argv[2]
    try:
        prev = c.get_model_version_by_alias(NAME, "champion").version
    except Exception:
        prev = None
    c.set_registered_model_alias(NAME, "champion", v)
    c.set_model_version_tag(NAME, v, f"{cmd}_at", datetime.now(timezone.utc).isoformat(timespec="seconds"))
    if prev and prev != v:
        c.set_registered_model_alias(NAME, "previous", prev)
    print(f"{cmd}: champion {prev} -> {v}")
for mv in sorted(c.search_model_versions(f"name='{NAME}'"), key=lambda m: int(m.version)):
    run = c.get_run(mv.run_id)
    print(f"v{mv.version} run {mv.run_id[:8]} {run.info.run_name:<14} aliases={c.get_model_version(NAME, mv.version).aliases} "
          f"days_saved={run.data.metrics.get('days_saved_model', float('nan')):.2f} late={run.data.metrics.get('late_frozen', float('nan')):.3f} "
          f"commit={run.data.tags.get('git_commit')}")
