"""Task 1: On-time delivery rate by courier for orders delivered in May 2026."""
import re
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

SRC = Path("/Users/shaziyashaikh/Downloads/task1_marketplace_delivery_sla_raw.csv")
OUT = Path(__file__).parent / "task1_output"
OUT.mkdir(exist_ok=True)

# ---------------------------------------------------------------- load & clean
raw = pd.read_csv(SRC)
df = raw.copy()

# Dates are dd-mm-yy
for c in ["order_date", "shipped_at", "delivered_at", "updated_at"]:
    df[c] = pd.to_datetime(df[c], format="%d-%m-%y", errors="coerce")

# Standardise text fields (case / spacing)
df["order_status"] = df["order_status"].str.strip().str.title()
df["payment_status"] = df["payment_status"].str.strip().str.title()
df["is_test_order"] = df["is_test_order"].str.strip().str.title()
df["city"] = df["city"].str.strip().replace({"Bangalore": "Bengaluru"})

COURIER_MAP = {"shipquick": "ShipQuick", "fastbee": "FastBee", "bluedart": "BlueDart"}
df["courier"] = (
    df["courier"].str.strip().str.lower().apply(lambda s: re.sub(r"[\s_-]+", "", s))
    .map(COURIER_MAP)
)

# Duplicates: keep the most recently updated record per order_id
df = (
    df.sort_values(["order_id", "updated_at"])
    .drop_duplicates("order_id", keep="last")
    .reset_index(drop=True)
)

# ---------------------------------------------------------------- eligibility
df["actual_transit_days"] = (df["delivered_at"] - df["shipped_at"]).dt.days

in_may = (df["delivered_at"] >= "2026-05-01") & (df["delivered_at"] < "2026-06-01")
df["exclusion_reason"] = pd.NA
df.loc[in_may.eq(False), "exclusion_reason"] = "Not delivered in May 2026"
df.loc[df["order_status"].ne("Delivered") & df["exclusion_reason"].isna(),
       "exclusion_reason"] = "Order not delivered (e.g. cancelled)"
df.loc[df["is_test_order"].eq("Yes") & df["exclusion_reason"].isna(),
       "exclusion_reason"] = "Test order"
df.loc[(df["promised_days"] <= 0) & df["exclusion_reason"].isna(),
       "exclusion_reason"] = "Invalid promised_days"
df.loc[(df["actual_transit_days"] < 0) & df["exclusion_reason"].isna(),
       "exclusion_reason"] = "Delivered before shipped"

elig = df[df["exclusion_reason"].isna()].copy()
elig["delivery_status"] = elig.apply(
    lambda r: "On Time" if r["actual_transit_days"] <= r["promised_days"] else "Late", axis=1
)
elig["delay_days"] = elig["actual_transit_days"] - elig["promised_days"]

# ---------------------------------------------------------------- summary
summary = (
    elig.groupby("courier")
    .agg(
        eligible_orders=("order_id", "count"),
        on_time_orders=("delivery_status", lambda s: (s == "On Time").sum()),
    )
    .reset_index()
)
summary["on_time_rate"] = (summary["on_time_orders"] / summary["eligible_orders"]).round(2)

print("Rows raw -> after dedupe:", len(raw), "->", len(df))
print("\nExcluded orders:")
print(df.loc[df["exclusion_reason"].notna(), ["order_id", "courier", "exclusion_reason"]]
      .to_string(index=False))
print("\nEligible orders:")
print(elig[["order_id", "courier", "city", "promised_days", "actual_transit_days",
            "delivery_status"]].to_string(index=False))
print("\nCourier summary:")
print(summary.to_string(index=False))

summary.to_csv(OUT / "courier_summary.csv", index=False)
elig.to_csv(OUT / "eligible_orders.csv", index=False)

# ---------------------------------------------------------------- charts
colors = {"On Time": "#2e8b57", "Late": "#d9534f"}

# Chart 1: on-time rate by courier
fig, ax = plt.subplots(figsize=(6, 4))
bars = ax.bar(summary["courier"], summary["on_time_rate"] * 100, color="#4c72b0")
for b, (_, r) in zip(bars, summary.iterrows()):
    ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1,
            f"{r.on_time_rate:.0%}\n({r.on_time_orders}/{r.eligible_orders})",
            ha="center", va="bottom", fontsize=9)
ax.set_ylim(0, 125)
ax.set_ylabel("On-time rate (%)")
ax.set_title("On-time delivery rate by courier (May 2026)")
fig.tight_layout()
fig.savefig(OUT / "chart1_on_time_rate_by_courier.png", dpi=150)

# Chart 2: promised vs actual transit days per order
fig, ax = plt.subplots(figsize=(7, 4))
x = range(len(elig))
w = 0.38
ax.bar([i - w / 2 for i in x], elig["promised_days"], w, label="Promised", color="#9aa5b1")
ax.bar([i + w / 2 for i in x], elig["actual_transit_days"], w,
       label="Actual", color=[colors[s] for s in elig["delivery_status"]])
ax.set_xticks(list(x))
ax.set_xticklabels([f"{o}\n{c}" for o, c in zip(elig["order_id"], elig["courier"])], fontsize=8)
ax.set_ylabel("Days")
ax.set_title("Promised vs actual transit days (green = on time, red = late)")
ax.legend()
fig.tight_layout()
fig.savefig(OUT / "chart2_promised_vs_actual.png", dpi=150)

# Chart 3: on-time vs late split by courier (stacked)
split = elig.pivot_table(index="courier", columns="delivery_status",
                         values="order_id", aggfunc="count", fill_value=0)
for col in ["On Time", "Late"]:
    if col not in split:
        split[col] = 0
fig, ax = plt.subplots(figsize=(6, 4))
split[["On Time", "Late"]].plot(kind="bar", stacked=True, ax=ax,
                                color=[colors["On Time"], colors["Late"]])
ax.set_ylabel("Orders")
ax.set_xlabel("")
ax.set_title("On-time vs late orders by courier")
plt.xticks(rotation=0)
fig.tight_layout()
fig.savefig(OUT / "chart3_on_time_vs_late.png", dpi=150)

# Show all charts in windows (close them to end the script)
plt.show()
