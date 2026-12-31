"""Send the 200 sample orders to the running service and compare with the pipeline's own promises."""
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080"

sample = json.load(open(ROOT / "service" / "model" / "sample.json"))
same, times = 0, []
for order, expected in zip(sample["orders"], sample["promise_days"]):
    request = urllib.request.Request(f"{URL}/promise", data=json.dumps(order).encode(),
                                     headers={"Content-Type": "application/json"})
    start = time.perf_counter()
    answer = json.load(urllib.request.urlopen(request, timeout=10))
    times.append((time.perf_counter() - start) * 1000)
    same += answer["promise_days"] == expected
result = {"orders": len(times), "same_promise": same, "p50_ms": round(sorted(times)[len(times) // 2], 1),
          "p95_ms": round(sorted(times)[int(0.95 * len(times)) - 1], 1),
          "model_version": answer["model_version"], "buffer_version": answer["buffer_version"]}
json.dump(result, open(ROOT / "reports" / "service_replay.json", "w"), indent=1)
print(json.dumps(result, indent=1))
sys.exit(0 if same == len(times) else 1)
