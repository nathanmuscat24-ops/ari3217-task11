"""C1: hide everything that happened after a date. Features of orders bought before that date must not change."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from delivery_promise import pipeline as P  # noqa: E402

DATE = pd.Timestamp("2018-03-01")


def features(orders, cfg):
    o = P.build_frame(orders, cfg)
    return o[o.purchased < DATE].set_index("order_id")[P.FEATURES]


def test_features_do_not_use_later_events():
    cfg = P.load_config()
    orders = P.load_olist()
    hidden = orders.copy()
    for event in ["approved", "carrier", "delivered", "review_created"]:
        hidden[event] = hidden[event].where(~(hidden[event] >= DATE))
    hidden.loc[orders.delivered.notna() & hidden.delivered.isna(), "status"] = "shipped"  # not dropped as errors
    hidden["review_score"] = None
    before, after = features(orders, cfg), features(hidden, cfg)
    same = before.index.intersection(after.index)
    assert len(same) == len(before) > 40_000
    pd.testing.assert_frame_equal(before, after.loc[before.index], check_categorical=False)
