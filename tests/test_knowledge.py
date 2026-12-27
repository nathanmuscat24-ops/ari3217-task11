"""Ask the graph our three questions and compare with the answers we expect."""
import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from delivery_promise.knowledge import KG_DIR, ask, build_graph, load_source  # noqa: E402

QUESTIONS = yaml.safe_load((KG_DIR / "competency_questions.yaml").read_text())


@pytest.fixture(scope="module")
def graph():
    return build_graph(*load_source())


@pytest.mark.parametrize("q", QUESTIONS, ids=lambda q: q["id"])
def test_question(graph, q):
    assert ask(graph, q["query"]) == sorted(q["expected"])
