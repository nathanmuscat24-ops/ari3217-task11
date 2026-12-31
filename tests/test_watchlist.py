"""The watch list may only use the prediction and the days passed, and must respect the capacity."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from delivery_promise.watchlist import choose_wait, daily_contacts, flag_day  # noqa: E402


def test_an_order_joins_after_its_predicted_day_and_before_its_promise():
    assert flag_day([10.2], [20], 3)[0] == 14
    assert np.isnan(flag_day([10.2], [12], 3)[0])


def orders(actual):
    n = len(actual)
    return pd.DataFrame({"bought": [pd.Timestamp("2018-03-01")] * n, "flag": [5.0] * n,
                         "promise": [10.0, 8.0, 9.0][:n], "actual": actual})


def test_delivered_orders_are_not_contacted():
    assert list(daily_contacts(orders([3.0, 12.0]), 5).index) == [1]


def test_a_busy_day_contacts_the_nearest_promise_first():
    days = daily_contacts(orders([np.inf] * 3), 1)
    assert list(days.sort_values().index) == [1, 2, 0]
    assert days.value_counts().max() == 1


def test_an_order_that_arrives_while_waiting_leaves_the_list():
    assert 2 not in daily_contacts(orders([np.inf, np.inf, 5.0]), 1).index


def test_a_smaller_capacity_waits_longer():
    rng = np.random.default_rng(0)
    predicted, actual = np.full(1000, 10.0), np.ceil(rng.exponential(10, 1000))
    promise = predicted + 9
    assert choose_wait(predicted, promise, actual, 10, 20) > choose_wait(predicted, promise, actual, 10, 35)
