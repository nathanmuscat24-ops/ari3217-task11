"""Release or verify the knowledge graph."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from delivery_promise.knowledge import KG_DIR, build_graph, fingerprint, load_source  # noqa: E402
from delivery_promise.rules import check_rules  # noqa: E402

command = sys.argv[1]
graph = build_graph(*load_source())
now = {
    "version": (KG_DIR / "VERSION").read_text().strip(),
    "facts": len(graph),
    "sha256": fingerprint(graph)
}

print(f"version {now['version']}: {now['facts']} facts, fingerprint {now['sha256'][:12]}")

found = check_rules(graph).drop_duplicates()
violations = found[found.severity == "Violation"]

print(f"{len(violations)} violations, {len(found) - len(violations)} warnings")

if len(violations):
    print(violations.head(10).to_string(index=False))
    sys.exit("FAIL: the graph breaks a rule")

if command == "release":
    (KG_DIR / "release.json").write_text(json.dumps(now, indent=2) + "\n")
    print("saved kg/release.json")
elif json.loads((KG_DIR / "release.json").read_text()) != now:
    sys.exit("FAIL: the graph is different from kg/release.json")
else:
    print("matches kg/release.json")
