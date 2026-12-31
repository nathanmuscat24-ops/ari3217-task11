"""The promise service. POST /promise turns one checkout into a delivery date.

python -m delivery_promise.service service/model
"""
import datetime as dt
import hashlib
import json
import math
import os
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from time import perf_counter

import lightgbm as lgb
import pandas as pd


class PromiseModel:
    """The trained model and its buffer. Each has its own version, so either can change alone."""

    def __init__(self, folder):
        folder = Path(folder)
        self.model = lgb.Booster(model_file=str(folder / "delivery_model.txt"))
        self.model_version = hashlib.sha256((folder / "delivery_model.txt").read_bytes()).hexdigest()[:12]
        config = json.loads((folder / "model_config.json").read_text())
        self.features, self.categorical = config["features"], config["categorical"]
        self.buffer_days, self.buffer_version = config["buffer_days"], config["buffer_version"]

    def check(self, order):
        """Only the checkout features are allowed in, so nothing written after the purchase can be used."""
        if not isinstance(order, dict) or set(order) != {"purchase_date", *self.features}:
            raise ValueError("the order must have purchase_date and exactly the model's features")
        for name in self.features:
            value = order[name]
            if value is None:
                continue
            if name in self.categorical:
                if not isinstance(value, str):
                    raise ValueError(f"{name} must be text")
            elif isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError(f"{name} must be a number")

    def promise(self, order):
        self.check(order)
        bought = dt.date.fromisoformat(order["purchase_date"])
        row = pd.DataFrame([{name: order[name] for name in self.features}])
        for name, levels in zip(self.categorical, self.model.pandas_categorical, strict=True):
            row[name] = pd.Categorical(row[name], categories=levels)
        for name in set(self.features) - set(self.categorical):
            row[name] = row[name].astype(float)
        median = float(self.model.predict(row, num_threads=1)[0])
        days = math.ceil(median + self.buffer_days)
        return {"promised_date": (bought + dt.timedelta(days=days)).isoformat(), "promise_days": days,
                "median_days": median, "model_version": self.model_version, "buffer_version": self.buffer_version}


class PromiseLog:
    """Saves each promise in Postgres for monitoring. Checkout still gets its answer if the database is down."""

    def __init__(self, url):
        self.url, self.connection = url, None

    def save(self, answer, elapsed_ms):
        if not self.url:
            return
        try:
            import psycopg
            if self.connection is None:
                self.connection = psycopg.connect(self.url, autocommit=True, connect_timeout=2)
                self.connection.execute(
                    "CREATE TABLE IF NOT EXISTS promises (at timestamptz DEFAULT now(), promise_days int, "
                    "median_days real, model_version text, buffer_version text, elapsed_ms real)")
            self.connection.execute(
                "INSERT INTO promises (promise_days, median_days, model_version, buffer_version, elapsed_ms) "
                "VALUES (%s, %s, %s, %s, %s)",
                (answer["promise_days"], answer["median_days"], answer["model_version"], answer["buffer_version"], elapsed_ms))
        except Exception as problem:
            self.connection = None
            print(f"promise not saved: {type(problem).__name__}", flush=True)


def make_server(folder, port=8080, database_url=None):
    model, log = PromiseModel(folder), PromiseLog(database_url)
    times = []

    class Handler(BaseHTTPRequestHandler):
        def reply(self, status, body):
            data = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path == "/health":
                self.reply(200, {"status": "ok", "model_version": model.model_version, "buffer_version": model.buffer_version})
            elif self.path == "/metrics":
                p95 = sorted(times)[math.ceil(0.95 * len(times)) - 1] if times else None
                self.reply(200, {"promises": len(times), "p95_ms": p95})
            else:
                self.reply(404, {"error": "unknown address"})

        def do_POST(self):
            if self.path != "/promise":
                return self.reply(404, {"error": "unknown address"})
            start = perf_counter()
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 16384:
                    raise ValueError("the request is empty or too long")
                answer = model.promise(json.loads(self.rfile.read(size)))
            except (ValueError, TypeError) as problem:
                return self.reply(400, {"error": str(problem)})
            elapsed_ms = (perf_counter() - start) * 1000
            times.append(elapsed_ms)
            self.reply(200, answer)
            log.save(answer, elapsed_ms)

        def log_message(self, *args):
            pass  # no order details in the logs

    return HTTPServer(("0.0.0.0", port), Handler)


if __name__ == "__main__":
    make_server(sys.argv[1], database_url=os.environ.get("DATABASE_URL")).serve_forever()
