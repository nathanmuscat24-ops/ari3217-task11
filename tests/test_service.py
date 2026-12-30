"""The service must give the right date, and refuse anything that is not known at checkout."""
import json
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from delivery_promise.service import make_server  # noqa: E402

ORDER = {"purchase_date": "2018-03-01", "price": 50.0, "customer_state": "SP"}


@pytest.fixture(scope="module")
def url(tmp_path_factory):
    """A tiny model that always predicts 10 days, with a 9 day buffer."""
    folder = tmp_path_factory.mktemp("model")
    X = pd.DataFrame({"price": np.arange(100.0), "customer_state": pd.Categorical(["SP", "RJ"] * 50)})
    lgb.LGBMRegressor(n_estimators=1, verbose=-1).fit(X, np.full(100, 10.0)).booster_.save_model(str(folder / "delivery_model.txt"))
    (folder / "model_config.json").write_text(json.dumps({
        "features": ["price", "customer_state"], "categorical": ["customer_state"], "buffer_days": 9.0, "buffer_version": "test-9d"}))
    server = make_server(folder, port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


def post(url, order):
    try:
        with urllib.request.urlopen(urllib.request.Request(f"{url}/promise", data=json.dumps(order).encode())) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as problem:
        return problem.code, json.load(problem)


def test_promise_is_a_date_with_both_versions(url):
    status, answer = post(url, ORDER)
    assert status == 200
    assert (answer["promised_date"], answer["promise_days"]) == ("2018-03-20", 19)
    assert answer["buffer_version"] == "test-9d" and len(answer["model_version"]) == 12


def test_a_column_written_after_checkout_is_refused(url):
    assert post(url, ORDER | {"review_score": 1})[0] == 400


def test_a_missing_or_wrong_value_is_refused(url):
    assert post(url, {"price": 50.0})[0] == 400
    assert post(url, ORDER | {"price": "fifty"})[0] == 400
    assert post(url, ORDER | {"purchase_date": "soon"})[0] == 400
