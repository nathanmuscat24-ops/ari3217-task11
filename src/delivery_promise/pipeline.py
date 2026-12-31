"""Task 11 given model, packaged from the course notebook (Sections 1 to 4 and 6).

The data loading, features, censoring rule, model and scoring are the notebook's own code.
Only the plumbing changed: paths and parameters come from config/config.yaml.
"""
from __future__ import annotations

import hashlib
import hmac
import os
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]

F = {"orders": "olist_orders_dataset.csv", "items": "olist_order_items_dataset.csv",
     "payments": "olist_order_payments_dataset.csv", "reviews": "olist_order_reviews_dataset.csv",
     "customers": "olist_customers_dataset.csv", "sellers": "olist_sellers_dataset.csv",
     "products": "olist_products_dataset.csv", "categories": "product_category_name_translation.csv",
     "geo": "olist_geolocation_dataset.csv"}

REGIONS = {"North": "AC AP AM PA RO RR TO", "Northeast": "AL BA CE MA PB PE PI RN SE",
           "Center-West": "DF GO MT MS", "Southeast": "ES MG RJ SP", "South": "PR RS SC"}
STATE_REGION = {s: r for r, ss in REGIONS.items() for s in ss.split()}

ORDER = ["n_items", "n_sellers", "price", "freight", "freight_ratio", "weight_kg", "volume_l", "photos", "category",
         "pay_type", "installments", "n_pay", "hour", "dow", "platform_orders_7d", "seller_orders_7d",
         "customer_state", "c_lat", "c_lng", "seller_hist_handling_days", "seller_hist_handling_n", "seller_hist_total_days"]
PLACE = ["seller_state", "seller_region", "customer_region", "route_class", "dist_km", "s_lat", "s_lng",
         "route_hist_transit_days", "route_hist_transit_n"]
FEATURES = ORDER + PLACE
CATEGORICAL = ["category", "pay_type", "customer_state", "seller_state", "customer_region", "seller_region", "route_class"]
# columns written after checkout: never allowed as features (Trap 2)
POST_PURCHASE = {"approved", "carrier", "delivered", "review_score", "review_created", "has_comment", "wismo_phrase",
                 "approval_hours", "carrier_days", "review_lead_days", "handling", "transit", "total", "y_days", "outcome"}


def load_config(path: Path | None = None) -> dict:
    cfg = yaml.safe_load(open(path or ROOT / "config" / "config.yaml"))
    for k in ["window_start", "window_end", "train_end", "valid_end", "cut"]:
        cfg[k] = pd.Timestamp(cfg[k])
    cfg["holdout"]["start"] = pd.Timestamp(cfg["holdout"]["start"])
    cfg["holdout"]["end"] = pd.Timestamp(cfg["holdout"]["end"])
    return cfg


def data_dir() -> Path:
    return Path(os.environ.get("OLIST_DIR", ROOT / "data" / "raw" / "olist"))


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def data_fingerprint(raw: Path) -> str:
    """One SHA-256 over the nine raw files' own hashes, in a fixed order."""
    return hashlib.sha256("".join(file_sha256(raw / F[k]) for k in sorted(F)).encode()).hexdigest()


def pseudonym(x: str) -> str:
    key = os.environ.get("OLIST_PSEUDONYM_KEY", "teaching-only-key").encode()
    return hmac.new(key, x.encode(), hashlib.sha256).hexdigest()[:12]


def haversine_km(lat1, lng1, lat2, lng2):
    lat1, lng1, lat2, lng2 = map(np.radians, [lat1, lng1, lat2, lng2])
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lng2 - lng1) / 2) ** 2
    return 6371 * 2 * np.arcsin(np.sqrt(a))


def load_olist(raw: Path | None = None) -> pd.DataFrame:
    """Section 1: one row per order. Review text is reduced to flags and dropped."""
    raw = raw or data_dir()
    cache = ROOT / "data" / "processed" / "11_orders.parquet"
    if cache.exists():
        return pd.read_parquet(cache)
    dates = ["order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
             "order_delivered_customer_date", "order_estimated_delivery_date"]
    o = pd.read_csv(raw / F["orders"], parse_dates=dates)
    o.columns = ["order_id", "customer_id", "status", "purchased", "approved", "carrier", "delivered", "estimated"]
    geo = pd.read_csv(raw / F["geo"], usecols=[0, 1, 2, 4], dtype={"geolocation_lat": "float32", "geolocation_lng": "float32"})
    geo.columns = ["zip", "lat", "lng", "state"]
    geo = geo[geo.lat.between(-34, 5.5) & geo.lng.between(-74, -34)]
    places = geo.groupby("zip").agg(lat=("lat", "median"), lng=("lng", "median"), zip_state=("state", lambda s: s.mode().iat[0]))
    cust = pd.read_csv(raw / F["customers"])
    cust["cust_pid"] = cust.customer_unique_id.map(pseudonym)
    cust = cust.join(places[["lat", "lng"]], on="customer_zip_code_prefix")
    o = o.merge(cust[["customer_id", "cust_pid", "customer_state", "lat", "lng"]], on="customer_id", how="left")
    o = o.drop(columns="customer_id").rename(columns={"lat": "c_lat_exact", "lng": "c_lng_exact"})
    it = pd.read_csv(raw / F["items"])
    prod = pd.read_csv(raw / F["products"])
    cats = pd.read_csv(raw / F["categories"])
    sel = pd.read_csv(raw / F["sellers"]).rename(columns={"seller_zip_code_prefix": "zip"}).join(places, on="zip")
    it = it.merge(prod, on="product_id", how="left").merge(cats, on="product_category_name", how="left")
    it["category"] = it.product_category_name_english.fillna(it.product_category_name).fillna("unknown")
    it["volume_l"] = it.product_length_cm * it.product_height_cm * it.product_width_cm / 1000
    it = it.sort_values(["order_id", "price"], ascending=[True, False])
    agg = it.groupby("order_id").agg(
        n_items=("order_item_id", "size"), n_sellers=("seller_id", "nunique"), price=("price", "sum"),
        freight=("freight_value", "sum"), weight_kg=("product_weight_g", "sum"), volume_l=("volume_l", "sum"),
        photos=("product_photos_qty", "mean"), category=("category", "first"), seller_id=("seller_id", "first"))
    agg["weight_kg"] /= 1000
    o = o.merge(agg, left_on="order_id", right_index=True, how="left")
    o = o.merge(sel[["seller_id", "seller_state", "lat", "lng"]].rename(columns={"lat": "s_lat", "lng": "s_lng"}),
                on="seller_id", how="left")
    o["dist_km"] = haversine_km(o.c_lat_exact, o.c_lng_exact, o.s_lat, o.s_lng)
    o["c_lat"], o["c_lng"] = o.c_lat_exact.round(1), o.c_lng_exact.round(1)
    o = o.drop(columns=["c_lat_exact", "c_lng_exact"])
    pay = pd.read_csv(raw / F["payments"]).sort_values("payment_value", ascending=False)
    pay = pay.groupby("order_id").agg(pay_type=("payment_type", "first"), installments=("payment_installments", "max"),
                                      n_pay=("payment_sequential", "size"))
    o = o.merge(pay, left_on="order_id", right_index=True, how="left")
    rv = pd.read_csv(raw / F["reviews"], parse_dates=["review_creation_date", "review_answer_timestamp"])
    rv = rv.sort_values("review_answer_timestamp").drop_duplicates("order_id", keep="last")
    o = o.merge(rv[["order_id", "review_score", "review_creation_date"]]
                .rename(columns={"review_creation_date": "review_created"}), on="order_id", how="left")
    cache.parent.mkdir(parents=True, exist_ok=True)
    o.to_parquet(cache)
    return o


def window_count(df: pd.DataFrame, key: str, days: int) -> pd.Series:
    d = df[[key, "purchased"]].sort_values([key, "purchased"])
    secs = d.purchased.values.astype("datetime64[s]").astype(np.int64); k = d[key].values
    out = np.zeros(len(d))
    starts = np.r_[0, np.flatnonzero(k[1:] != k[:-1]) + 1, len(d)]
    for s, e in zip(starts[:-1], starts[1:]):
        ts = secs[s:e]; out[s:e] = np.arange(e - s) - np.searchsorted(ts, ts - days * 86400, side="left")
    return pd.Series(out, index=d.index).reindex(df.index)


def asof_mean(df: pd.DataFrame, key: str, event: str, value: str, name: str) -> None:
    E = df[[key, event, value]].dropna().sort_values(event)
    E["cs"] = E.groupby(key)[value].cumsum(); E["cn"] = E.groupby(key).cumcount() + 1
    Q = df[["purchased", key]].reset_index().sort_values("purchased")
    m = pd.merge_asof(Q, E[[key, event, "cs", "cn"]].rename(columns={event: "t"}), left_on="purchased", right_on="t",
                      by=key, allow_exact_matches=False).set_index("index").sort_index()
    df[name] = m.cs / m.cn
    df[name.replace("_days", "_n")] = m.cn.fillna(0)


def build_frame(orders_all: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Sections 2 and 3: population, label, legacy promise and checkout-time features."""
    o = orders_all.copy()
    o["seller_id"] = o.seller_id.fillna("none"); o["seller_state"] = o.seller_state.fillna("??")
    o["platform_orders_7d"] = window_count(o.assign(all_orders="x"), "all_orders", 7)
    o["seller_orders_7d"] = window_count(o, "seller_id", 7)
    in_window = (o.purchased >= cfg["window_start"]) & (o.purchased < cfg["window_end"])
    cancelled = in_window & o.status.isin(["canceled", "unavailable"])
    no_date = in_window & (o.status == "delivered") & o.delivered.isna()
    o = o[in_window & ~cancelled & ~no_date].sort_values("purchased").reset_index(drop=True)
    o["pday"] = o.purchased.dt.normalize()
    o["y_days"] = (o.delivered.dt.normalize() - o.pday).dt.days
    o["legacy_promise"] = (o.estimated - o.pday).dt.days
    y_final = o.y_days.fillna(np.inf).values
    o["outcome"] = np.select([o.y_days.isna(), y_final > o.legacy_promise], ["never delivered", "late"], "on time")
    o["handling"] = ((o.carrier - o.purchased).dt.total_seconds() / 86400).where(lambda s: s >= 0)
    o["transit"] = ((o.delivered - o.carrier).dt.total_seconds() / 86400).where(lambda s: s >= 0)
    o["total"] = (o.delivered - o.purchased).dt.total_seconds() / 86400
    o["route"] = o.seller_state + ">" + o.customer_state
    asof_mean(o, "seller_id", "carrier", "handling", "seller_hist_handling_days")
    asof_mean(o, "seller_id", "delivered", "total", "seller_hist_total_days")
    asof_mean(o, "route", "delivered", "transit", "route_hist_transit_days")
    o["hour"], o["dow"] = o.purchased.dt.hour, o.purchased.dt.day_of_week
    o["freight_ratio"] = o.freight / o.price
    o["customer_region"] = o.customer_state.map(STATE_REGION)
    o["seller_region"] = o.seller_state.map(STATE_REGION).fillna("unknown")
    o["route_class"] = np.select([o.seller_state == o.customer_state, o.seller_region == o.customer_region],
                                 ["same state", "same region"], "inter-region")
    for c in CATEGORICAL:
        o[c] = o[c].astype("category")
    return o


def extract_end(orders_all: pd.DataFrame) -> pd.Timestamp:
    return orders_all.review_created.max().normalize() + pd.Timedelta(days=1)


def days_asof(d: pd.DataFrame, asof: pd.Timestamp) -> np.ndarray:
    """Days to delivery as known on `asof`; inf = not delivered by then."""
    return np.where(d.delivered < asof, d.y_days, np.inf)


def train_target(d: pd.DataFrame, asof: pd.Timestamp) -> np.ndarray:
    """The censoring rule: an order still undelivered on `asof` keeps its age as a lower bound."""
    y = days_asof(d, asof)
    return np.where(np.isfinite(y), y, (asof.normalize() - d.pday).dt.days.values)


def fit(cols, X, y, cfg, alpha=None):
    params = dict(cfg["lgb_params"], random_state=cfg["seed"], n_jobs=cfg["n_jobs"])
    return lgb.LGBMRegressor(alpha=alpha if alpha is not None else cfg["eta_quantile"], **params).fit(X[cols], y)


def mae(y, p):
    f = np.isfinite(y)
    return float(np.abs(y[f] - p[f]).mean())


OFFSETS = np.arange(-15, 45, 0.5)


def frontier(y, base, offsets=OFFSETS) -> pd.DataFrame:
    P = np.ceil(base[None, :] + offsets[:, None])
    return pd.DataFrame({"offset": offsets, "late": (y[None, :] > P).mean(1), "promise": P.mean(1)})


def buffer_for(y, base, max_late):
    f = frontier(y, base)
    return float(f[f.late <= max_late].offset.iloc[0])


def buffer_by_cost(y, predicted, late_cost, day_value):
    """The buffer with the lowest total cost: late orders plus the length of the promise.

    None means the prices make no sense together: days are so valuable that promising "today" always wins.
    """
    f = frontier(y, predicted)
    cost = late_cost * f.late + day_value * f.promise
    best = cost.idxmin()
    return None if best == 0 else float(f.offset[best])


def choose_buffer(y, predicted, cfg):
    """The rule in config.yaml picks the buffer (ADR 0004)."""
    if cfg["buffer_rule"] == "cost":
        return buffer_by_cost(y, predicted, cfg["cost_late_brl"], cfg["value_per_day_brl"])
    return buffer_for(y, predicted, cfg["max_late_rate"])


def promise_at(y, base, late):
    f = frontier(y, base)
    return float(f[f.late <= late].promise.iloc[0])


def saved(y, p, leg):
    """Legacy mean promise minus the model's, with the model's buffer set to match the legacy's late rate."""
    return leg.mean() - promise_at(y, p, float((y > leg).mean()))


def holdout_frame(o: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    h = cfg["holdout"]
    return o[(o.purchased >= h["start"]) & (o.purchased < h["end"])]


def holdout_sha256(te: pd.DataFrame, y_te: np.ndarray) -> str:
    return hashlib.sha256(pd.DataFrame({"order_id": te.order_id.values, "days": y_te}).to_csv(index=False).encode()).hexdigest()


def psi(ref, cur, bins=10):
    edges = np.unique(np.quantile(ref, np.linspace(0, 1, bins + 1))); edges[0], edges[-1] = -np.inf, np.inf
    r = np.histogram(ref, edges)[0] / len(ref) + 1e-6
    c = np.histogram(cur, edges)[0] / len(cur) + 1e-6
    return float(np.sum((c - r) * np.log(c / r)))


def psi_cat(ref, cur):
    r = ref.value_counts(normalize=True); c = cur.value_counts(normalize=True)
    idx = r.index.union(c.index); r = r.reindex(idx).fillna(0) + 1e-4; c = c.reindex(idx).fillna(0) + 1e-4
    return float(np.sum((c - r) * np.log(c / r)))


def run(cfg: dict, train_end=None, valid_end=None, cut=None, seed=None) -> dict:
    """Train the given model on a window and score the frozen holdout. Defaults are the notebook's window."""
    cfg = dict(cfg)
    if seed is not None:
        cfg["seed"] = seed
    train_end, valid_end, cut = train_end or cfg["train_end"], valid_end or cfg["valid_end"], cut or cfg["cut"]
    orders_all = load_olist()
    o = build_frame(orders_all, cfg)
    end = extract_end(orders_all)
    tr = o[o.purchased < train_end]
    va = o[(o.purchased >= train_end) & (o.purchased < valid_end)]
    te = holdout_frame(o, cfg)
    y_tr, y_va, y_te = train_target(tr, cut), days_asof(va, cut), days_asof(te, end)
    model = fit(FEATURES, tr, y_tr, cfg)
    p_va, p_te = model.predict(va[FEATURES]), model.predict(te[FEATURES])
    buffer = choose_buffer(y_va, p_va, cfg)
    legacy = te.legacy_promise.values.astype(float)
    promise = np.ceil(p_te + buffer)
    route_median = pd.Series(y_tr, index=tr.index).groupby(tr.route.values).median()
    p_route = te.route.map(route_median).astype(float).fillna(np.median(y_tr)).values
    return dict(cfg=cfg, o=o, orders_all=orders_all, extract_end=end, tr=tr, va=va, te=te, y_tr=y_tr, y_va=y_va,
                y_te=y_te, model=model, p_va=p_va, p_te=p_te, p_route=p_route, buffer=buffer, legacy=legacy,
                promise=promise, train_end=train_end, valid_end=valid_end, cut=cut)


def holdout_metrics(r: dict, n_boot: int = 200) -> dict:
    """Every candidate gate metric on the frozen holdout, with the baselines and bootstrap intervals."""
    y, p, leg, prom, pr = r["y_te"], r["p_te"], r["legacy"], r["promise"], r["p_route"]
    rng = np.random.default_rng(r["cfg"]["seed"] + 1)
    idx = [rng.integers(0, len(y), len(y)) for _ in range(n_boot)]
    def ci(fn):
        b = [fn(i) for i in idx]
        return float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))
    m = {
        "mae_model": mae(y, p), "mae_route": mae(y, pr),
        "days_saved_model": saved(y, p, leg), "days_saved_route": saved(y, pr, leg),
        "late_frozen": float((y > prom).mean()), "late_legacy": float((y > leg).mean()),
        "promise_frozen": float(prom.mean()), "promise_legacy": float(leg.mean()),
        "valid_mae": mae(r["y_va"], r["p_va"]), "buffer_days": r["buffer"],
    }
    m["mae_ci_model"] = ci(lambda i: mae(y[i], p[i]))
    m["mae_ci_route"] = ci(lambda i: mae(y[i], pr[i]))
    m["mae_diff_ci"] = ci(lambda i: mae(y[i], pr[i]) - mae(y[i], p[i]))
    m["days_saved_ci_model"] = ci(lambda i: saved(y[i], p[i], leg[i]))
    m["days_saved_ci_route"] = ci(lambda i: saved(y[i], pr[i], leg[i]))
    m["late_frozen_ci"] = ci(lambda i: float((y[i] > prom[i]).mean()))
    m["promise_gap_ci"] = ci(lambda i: float(prom[i].mean() - leg[i].mean()))
    return m
