"""The cost rule must react to the two prices in the right direction."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from buffer_cost import buffer_by_cost  # noqa: E402

rng = np.random.default_rng(1)
PREDICTED = np.full(2000, 10.0)
ACTUAL = np.ceil(10 + rng.exponential(5, 2000))


def test_dearer_late_orders_give_a_longer_buffer():
    assert buffer_by_cost(ACTUAL, PREDICTED, 60, 0.5) > buffer_by_cost(ACTUAL, PREDICTED, 30, 0.5)


def test_dearer_days_give_a_shorter_buffer():
    assert buffer_by_cost(ACTUAL, PREDICTED, 60, 1.0) < buffer_by_cost(ACTUAL, PREDICTED, 60, 0.5)


def test_no_buffer_when_days_are_worth_more_than_late_orders():
    assert buffer_by_cost(ACTUAL, PREDICTED, 1, 5.0) is None
