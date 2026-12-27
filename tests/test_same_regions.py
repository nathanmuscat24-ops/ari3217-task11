"""The model's lookup table and the graph's region table must say the same thing."""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from delivery_promise.knowledge import KG_DIR  # noqa: E402
from delivery_promise.pipeline import STATE_REGION  # noqa: E402


def test_both_tables_have_the_same_regions():
    table = pd.read_csv(KG_DIR / "state_regions.csv")
    assert dict(zip(table.state, table.region)) == STATE_REGION
