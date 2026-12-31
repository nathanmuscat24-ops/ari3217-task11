"""Score the recorded answers again after a check changes. It needs no model."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from delivery_promise.assistant import final_answer, problems, score  # noqa: E402

golden = json.loads((ROOT / "assistant" / "golden.json").read_text())
for path in sorted((ROOT / "assistant").glob("answers_*.json")):
    saved = json.loads(path.read_text())
    saved["scores"].update({k: round(v, 4) for k, v in score(saved["answers"], golden).items()})
    saved["scores"] = {k: saved["scores"][k] for k in [*score(saved["answers"], golden), "p50_seconds", "p95_seconds",
                                                       "tokens_in", "tokens_out", "euro_per_1000_answers"]}
    path.write_text(json.dumps(saved, indent=1, ensure_ascii=False) + "\n")
    fixed = sum(final_answer(a, g["facts"])["from"] == "fixed text" for a, g in zip(saved["answers"], golden, strict=True))
    print(f"\n{path.name}: {saved['model']}, {fixed} of {len(golden)} answers replaced by the fixed text")
    print("\n".join(f"  {k:<24}{v}" for k, v in saved["scores"].items()))
    if saved["prompt"] != "v1":  # v1 has a problem in almost every answer
        for a, g in zip(saved["answers"], golden, strict=True):
            if problems(a, g["facts"]):
                print("  problem:", g["situation"], problems(a, g["facts"]))
