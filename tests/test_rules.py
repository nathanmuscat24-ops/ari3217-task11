"""The real data must pass the rules, and two mistakes in the region table must not."""

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from delivery_promise.knowledge import build_graph, load_source  # noqa: E402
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
