"""The real data must pass the rules, and two mistakes in the region table must not."""

import sys
from pathlib import Path

import pandas as pd
import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from delivery_promise.knowledge import KG_DIR, ask, build_graph, load_source  # noqa: E402
from delivery_promise.pipeline import STATE_REGION  # noqa: E402
from delivery_promise.rules import check_rules  # noqa: E402


@pytest.fixture(scope="module")
def source():
    return load_source()


def violations(sellers, categories, regions):
    found = check_rules(build_graph(sellers, categories, regions))
    return set(found[found.severity == "Violation"].message)


def test_real_data_passes(source):
    assert violations(*source) == set()


def test_state_listed_twice_is_caught(source):
    sellers, categories, regions = source
    twice = pd.concat([regions, pd.DataFrame([{"state": "MG", "region": "South", "name": "Minas Gerais"}])])
    assert "state needs exactly one region" in violations(sellers, categories, twice)


def test_state_left_out_is_caught(source):
    sellers, categories, regions = source
    assert "seller needs exactly one known state" in violations(sellers, categories, regions[regions.state != "MG"])


def test_wrong_region_is_caught_by_cq1_and_table_check(source):
    sellers, categories, regions = source
    wrong = regions.copy()
    wrong.loc[wrong.state == "MG", "region"] = "South"
    graph = build_graph(sellers, categories, wrong)
    questions = yaml.safe_load((KG_DIR / "competency_questions.yaml").read_text())
    cq1 = next(q for q in questions if q["id"] == "CQ1")
    assert violations(sellers, categories, wrong) == set()
    assert dict(zip(wrong.state, wrong.region)) != STATE_REGION
    assert ask(graph, cq1["query"]) != sorted(cq1["expected"])


def test_wrong_region_for_unused_state_can_escape_checks(source):
    sellers, categories, regions = source
    wrong = regions.copy()
    wrong.loc[wrong.state == "RR", "region"] = "South"
    wrong_lookup = STATE_REGION | {"RR": "South"}
    graph = build_graph(sellers, categories, wrong)
    questions = yaml.safe_load((KG_DIR / "competency_questions.yaml").read_text())
    assert violations(sellers, categories, wrong) == set()
    assert dict(zip(wrong.state, wrong.region)) == wrong_lookup
    assert all(ask(graph, q["query"]) == sorted(q["expected"]) for q in questions)
