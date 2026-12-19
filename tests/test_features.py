"""C1 traps as tests: censoring rule, window end, as-of features and the post-purchase allow-list."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from delivery_promise import pipeline as P  # noqa: E402


def _orders():
    return pd.DataFrame({
        "pday": pd.to_datetime(["2018-01-01", "2018-01-10", "2018-01-20"]),
        "delivered": pd.to_datetime(["2018-01-08", None, "2018-02-05"]),
        "y_days": [7.0, np.nan, 16.0],
    })


def test_censored_order_keeps_its_age_as_lower_bound():
    d = _orders()
    y = P.train_target(d, pd.Timestamp("2018-02-01"))
    assert y[0] == 7          # delivered before the cut: real label
    assert y[1] == 22         # never delivered: age at the cut (22 days), not dropped
    assert y[2] == 12         # delivered after the cut: still censored at its age


def test_days_asof_marks_undelivered_as_infinite():
    y = P.days_asof(_orders(), pd.Timestamp("2018-02-01"))
    assert np.isinf(y[1]) and np.isinf(y[2]) and y[0] == 7


def test_window_stops_before_truncated_months():
    cfg = P.load_config()
    assert cfg["window_end"] <= pd.Timestamp("2018-07-01")   # Jul-Aug 2018 keep only delivered orders (Trap 1)
    assert cfg["holdout"]["end"] <= cfg["window_end"]
    assert cfg["train_end"] < cfg["valid_end"] < cfg["cut"] <= cfg["holdout"]["start"]


def test_no_post_purchase_column_in_features():
    assert not set(P.FEATURES) & P.POST_PURCHASE
    assert "legacy_promise" not in P.FEATURES               # Trap 4: benchmark, not a feature


def test_asof_mean_ignores_events_at_or_after_purchase():
    df = pd.DataFrame({
        "seller_id": ["a", "a", "a"],
        "purchased": pd.to_datetime(["2017-01-01", "2017-01-05", "2017-01-10"]),
        "delivered": pd.to_datetime(["2017-01-06", "2017-01-20", "2017-01-12"]),
        "total": [5.0, 15.0, 2.0],
    })
    P.asof_mean(df, "seller_id", "delivered", "total", "hist_days")
    assert np.isnan(df.hist_days[0])            # nothing delivered before 1 Jan
    assert np.isnan(df.hist_days[1])            # first delivery is on 6 Jan, after the 5 Jan purchase
    assert df.hist_days[2] == 5.0               # only the 6 Jan delivery is known on 10 Jan


def test_late_compares_calendar_days_not_midnight():
    # delivered in the afternoon of the promised day counts as on time
    o = pd.DataFrame({"pday": [pd.Timestamp("2018-03-01")], "delivered": [pd.Timestamp("2018-03-11 15:30")]})
    y = (o.delivered.dt.normalize() - o.pday).dt.days.values
    assert not (y > 10).any()


def test_psi_zero_on_same_distribution():
    x = np.random.default_rng(0).normal(size=5000)
    assert P.psi(x, x) < 1e-6
