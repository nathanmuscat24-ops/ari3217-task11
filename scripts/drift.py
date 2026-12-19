"""Input drift (PSI against the training months) and the model's metric per month, on one time axis."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from delivery_promise import pipeline as P  # noqa: E402

cfg = P.load_config()
r = P.run(cfg)
o, model, end, buf = r["o"], r["model"], r["extract_end"], r["buffer"]
o = o.assign(p_frozen=model.predict(o[P.FEATURES]), month=o.purchased.dt.to_period("M"))
ref = o[o.purchased < cfg["train_end"]]
rows = []
for mth in pd.period_range("2017-12", "2018-06", freq="M"):
    d = o[o.month == mth]
    y = P.days_asof(d, end)
    prom = np.ceil(d.p_frozen.values + buf)
    # partial labels: what is known 14 days after the month ends (late = past its promise and undelivered, or delivered late)
    seen = (mth + 1).to_timestamp() + pd.Timedelta(days=14)
    y_part = P.days_asof(d, seen)
    due = (d.pday + pd.to_timedelta(prom, unit="D")).values < np.datetime64(seen)
    rows.append({"month": str(mth), "orders": len(d),
                 "PSI platform_orders_7d": P.psi(ref.platform_orders_7d, d.platform_orders_7d),
                 "PSI dist_km": P.psi(ref.dist_km.dropna(), d.dist_km.dropna()),
                 "PSI category": P.psi_cat(ref.category, d.category),
                 "PSI seller_state": P.psi_cat(ref.seller_state, d.seller_state),
                 "PSI predicted days": P.psi(ref.p_frozen, d.p_frozen),
                 "frozen late (final)": float((y > prom).mean()),
                 "frozen late (partial, +14d)": float((y_part[due] > prom[due]).mean()) if due.any() else np.nan,
                 "legacy late (final)": float((y > d.legacy_promise.values).mean()),
                 "bias (days)": float(np.mean((y - d.p_frozen.values)[np.isfinite(y)])),
                 "MAE": P.mae(y, d.p_frozen.values)})
mon = pd.DataFrame(rows)
(ROOT / "reports").mkdir(exist_ok=True)
mon.to_csv(ROOT / "reports" / "drift_by_month.csv", index=False)
print(mon.round(3).to_string(index=False))

t = pd.PeriodIndex(mon.month, freq="M").to_timestamp()
fig, ax = plt.subplots(figsize=(9, 4.8))
for c, col in [("PSI category", "#2a78d6"), ("PSI predicted days", "#1baf7a"), ("PSI seller_state", "#898781")]:
    ax.plot(t, mon[c], "-o", ms=4, lw=2, color=col, label=c)
ax.axhline(cfg["psi_alert"], color="#2a78d6", ls=":", lw=1)
ax.text(t[-1], cfg["psi_alert"] - 0.03, f"notebook PSI alert {cfg['psi_alert']}", fontsize=7, color="#2a78d6", ha="right")
ax.axhline(0.5, color="#1baf7a", ls=":", lw=1)
ax.text(t[-1], 0.51, "proposed alert: PSI predicted days 0.5", fontsize=7, color="#1baf7a", ha="right")
ax.set_ylabel("PSI vs Jan–Nov 2017"); ax.set_ylim(0, max(0.7, mon[["PSI category", "PSI predicted days"]].max().max() * 1.2))
ax2 = ax.twinx()
ax2.plot(t, mon["frozen late (final)"] * 100, "-s", ms=5, lw=2.5, color="#eb6834", label="frozen late % (final)")
ax2.plot(t, mon["legacy late (final)"] * 100, "--", lw=1.5, color="#eda100", label="legacy late %")
ax2.axhline(cfg["max_late_rate"] * 100, color="#eb6834", ls=":", lw=1); ax2.text(t[4], cfg["max_late_rate"] * 100 + 0.4, "8% late ceiling", fontsize=7, color="#eb6834")
ax2.set_ylabel("late or never delivered (%)"); ax2.set_ylim(0, 25)
for i, v in enumerate(mon["PSI platform_orders_7d"]):
    ax.annotate(f"{v:.1f}", (t[i], ax.get_ylim()[1] * 0.93), ha="center", fontsize=7, color="#52514e")
ax.text(t[0], ax.get_ylim()[1] * 0.985, "PSI platform_orders_7d (off scale):", fontsize=7, color="#52514e", va="top")
h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=5, frameon=False)
ax.set_title("Input drift and the frozen model's late rate, by purchase month", loc="left", fontsize=11, fontweight="bold")
fig.tight_layout(); fig.savefig(ROOT / "reports" / "drift.png", dpi=160)
print("saved reports/drift.png")
