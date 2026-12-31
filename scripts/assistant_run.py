"""Ask the local model all 60 golden questions, save its answers for CI and log the run to MLflow.

Needs Ollama running and the model from config.yaml: ollama pull qwen2.5:3b
"""
import json
import platform
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import mlflow
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from delivery_promise import pipeline as P  # noqa: E402
from delivery_promise.assistant import ask, load_prompt, problems, score  # noqa: E402

WATTS, PRICE_KWH = 30, 0.15  # assumed laptop power while answering, and euro per kWh

llm = P.load_config()["llm"]
if len(sys.argv) > 1:  # try another prompt version: python scripts/assistant_run.py v2
    llm["prompt"] = sys.argv[1]
prompt, prompt_hash = load_prompt(llm)
golden = json.loads((ROOT / "assistant" / "golden.json").read_text())
models = json.load(urllib.request.urlopen(llm["base_url"].replace("/v1", "/api/tags")))["models"]
digest = next(m["digest"][:12] for m in models if m["name"] == llm["model"])
ask(golden[0]["facts"], prompt, llm)  # load the model before timing it

answers, seconds, tokens = [], [], []
for g in golden:
    start = time.perf_counter()
    raw, used = ask(g["facts"], prompt, llm)
    seconds.append(time.perf_counter() - start)
    tokens.append((used["prompt_tokens"], used["completion_tokens"]))
    answers.append(raw)
    wrong = problems(raw, g["facts"])
    print(f"{g['facts']['order'][:9]:<10}{g['situation']:<18}{'ok' if not wrong else ', '.join(wrong)}", flush=True)

scores = score(answers, golden) | {
    "p50_seconds": np.percentile(seconds, 50), "p95_seconds": np.percentile(seconds, 95),
    "tokens_in": np.mean([t[0] for t in tokens]), "tokens_out": np.mean([t[1] for t in tokens]),
    "euro_per_1000_answers": 1000 * np.mean(seconds) / 3600 * WATTS / 1000 * PRICE_KWH,
}
scores = {k: round(float(v), 4) for k, v in scores.items()}
info = {"model": llm["model"], "model_digest": digest, "prompt": llm["prompt"], "prompt_hash": prompt_hash,
        "temperature": llm["temperature"], "base_url": llm["base_url"], "provider": "Ollama, local",
        "hardware": f"{platform.system()} {platform.machine()}"}
(ROOT / "assistant" / f"answers_{llm['prompt']}.json").write_text(
    json.dumps({**info, "scores": scores, "answers": answers}, indent=1, ensure_ascii=False) + "\n")

mlflow.set_tracking_uri(f"sqlite:///{ROOT / 'mlflow.db'}")
mlflow.set_experiment("task11-assistant")
with mlflow.start_run(run_name=f"{llm['model']} prompt {llm['prompt']}"):
    mlflow.log_params(info)
    mlflow.log_metrics(scores)
    mlflow.set_tag("git_commit", subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip())
print(json.dumps(scores, indent=1))
