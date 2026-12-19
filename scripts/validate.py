"""Data contract on the nine raw Olist files: schema, keys and value ranges. Exit 1 on any breach."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from delivery_promise.pipeline import F, data_dir  # noqa: E402

raw = data_dir()
errors = []


def check(cond, msg):
    if not cond:
        errors.append(msg)


REQUIRED = {
    "orders": ["order_id", "customer_id", "order_status", "order_purchase_timestamp", "order_approved_at",
               "order_delivered_carrier_date", "order_delivered_customer_date", "order_estimated_delivery_date"],
    "items": ["order_id", "order_item_id", "product_id", "seller_id", "price", "freight_value"],
    "payments": ["order_id", "payment_sequential", "payment_type", "payment_installments", "payment_value"],
    "reviews": ["review_id", "order_id", "review_score", "review_creation_date", "review_answer_timestamp"],
    "customers": ["customer_id", "customer_unique_id", "customer_zip_code_prefix", "customer_state"],
    "sellers": ["seller_id", "seller_zip_code_prefix", "seller_state"],
    "products": ["product_id", "product_category_name", "product_weight_g"],
    "categories": ["product_category_name", "product_category_name_english"],
    "geo": ["geolocation_zip_code_prefix", "geolocation_lat", "geolocation_lng", "geolocation_state"],
}
for k, cols in REQUIRED.items():
    p = raw / F[k]
    check(p.exists(), f"missing file {F[k]}")
    if p.exists():
        head = pd.read_csv(p, nrows=5)
        missing = set(cols) - set(head.columns)
        check(not missing, f"{F[k]}: missing columns {sorted(missing)}")

if not errors:
    o = pd.read_csv(raw / F["orders"], parse_dates=REQUIRED["orders"][3:])
    check(o.order_id.is_unique, "orders: order_id not unique")
    check(len(o) > 90_000, f"orders: only {len(o):,} rows")
    statuses = {"delivered", "shipped", "canceled", "unavailable", "invoiced", "processing", "created", "approved"}
    check(set(o.order_status.unique()) <= statuses, "orders: unknown status")
    check(o.order_purchase_timestamp.notna().all(), "orders: purchase timestamp missing")
    check((o.order_estimated_delivery_date >= o.order_purchase_timestamp.dt.normalize()).all(),
          "orders: estimated date before purchase")
    d = o.order_delivered_customer_date
    check(((d >= o.order_purchase_timestamp) | d.isna()).all(), "orders: delivered before purchase")
    it = pd.read_csv(raw / F["items"])
    check((it.price > 0).all() and (it.freight_value >= 0).all(), "items: price or freight out of range")
    check(it.order_id.isin(o.order_id).all(), "items: order_id not in orders")
    rv = pd.read_csv(raw / F["reviews"], usecols=["review_score"])
    check(rv.review_score.between(1, 5).all(), "reviews: score outside 1 to 5")
    geo = pd.read_csv(raw / F["geo"], usecols=[1, 2])
    inside = geo.geolocation_lat.between(-34, 5.5) & geo.geolocation_lng.between(-74, -34)
    check((~inside).sum() < 100, f"geolocation: {(~inside).sum()} points outside Brazil (expected 42)")
    carrier_before = (o.order_delivered_carrier_date < o.order_purchase_timestamp).sum()
    check(carrier_before < 200, f"orders: {carrier_before} hand-offs before purchase (expected about 84)")

if errors:
    print("DATA VALIDATION FAILED"); [print(" -", e) for e in errors]; sys.exit(1)
print(f"data validation passed: 9 files, contract checks OK ({raw})")
