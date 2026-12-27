
import pandas as pd
from pathlib import Path

orders = pd.read_csv("data/orders.csv")
experiment = pd.read_csv("data/experiment_assignment.csv")
stores = pd.read_csv("data/stores.csv")

raw_count = len(orders)
quality_report = []

def audit(issue, affected, before, after):
    quality_report.append({
        "issue": issue,
        "rows_affected": int(affected),
        "rows_before": before,
        "rows_after": after
    })

raw_utc = orders["created_at"].str.endswith("Z").sum()

before = len(orders)
orders = orders.drop_duplicates().copy()

exact_duplicates = before - len(orders)

audit("Exact duplicates", exact_duplicates,
      before, len(orders))

city_mapping = {
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad"
}

original_city = orders["city"].copy()

orders["city"] = (
    orders["city"]
    .str.strip()
    .str.lower()
    .map(city_mapping)
)

assert orders["city"].notna().all()

city_fixed = (original_city != orders["city"]).sum()

audit("City spelling correction", city_fixed,
      len(orders), len(orders))

utc_mask = orders["created_at"].str.endswith("Z")

orders["created_at_ist"] = pd.NaT

orders.loc[utc_mask, "created_at_ist"] = (
    pd.to_datetime(
        orders.loc[utc_mask, "created_at"],
        utc=True
    )
    .dt.tz_convert("Asia/Kolkata")
    .dt.tz_localize(None)
)

orders.loc[~utc_mask, "created_at_ist"] = (
    pd.to_datetime(
        orders.loc[~utc_mask, "created_at"]
    )
)

assert orders["created_at_ist"].notna().all()

audit("UTC to IST conversion", utc_mask.sum(),
      len(orders), len(orders))


compare_columns = [
    col for col in orders.columns
    if col not in ["created_at", "source_system"]
]

normalized = orders[compare_columns].drop_duplicates()

if normalized["order_id"].duplicated().any():
    raise ValueError(
        "Conflicting order IDs remain after normalization"
    )


before = len(orders)

orders = orders.drop_duplicates(
    subset="order_id"
).copy()

additional_duplicates = before - len(orders)

audit("Additional duplicate IDs",
      additional_duplicates, before, len(orders))


before = len(orders)

orders = orders[~orders["is_test"]].copy()

test_removed = before - len(orders)

audit("Test orders", test_removed,
      before, len(orders))


refunds = orders[
    orders["status"] == "REFUNDED"
].copy()

refunds["original_order_id"] = (
    refunds["order_id"].str.replace(
        r"-R$", "", regex=True
    )
)

refunds["refund_amount"] = -refunds["gmv"]

refund_summary = (
    refunds.groupby("original_order_id")
    ["refund_amount"]
    .sum()
)


before = len(orders)

cancelled_count = (
    orders["status"] == "CANCELLED"
).sum()

delivered = orders[
    orders["status"] == "DELIVERED"
].copy()

audit("Refund transaction rows separated",
      len(refunds), before, before - len(refunds))

audit("Cancelled orders excluded",
      cancelled_count,
      before - len(refunds),
      len(delivered))


delivered["refund_amount"] = (
    delivered["order_id"]
    .map(refund_summary)
    .fillna(0)
)

unmatched_refunds = (
    ~refunds["original_order_id"]
    .isin(delivered["order_id"])
).sum()

delivered["net_gmv"] = (
    delivered["gmv"]
    - delivered["refund_amount"]
)


delivered["date"] = (
    delivered["created_at_ist"].dt.normalize()
)

delivered["hour"] = (
    delivered["created_at_ist"].dt.hour
)

delivered["hour_band"] = "Day"

delivered.loc[
    delivered["hour"].between(0, 3),
    "hour_band"
] = "Night"

launch_date = pd.Timestamp("2026-09-28")

delivered["since_launch"] = (
    delivered["created_at_ist"] >= launch_date
)

delivered["week"] = (
    (delivered["date"] -
     pd.Timestamp("2026-08-03"))
    .dt.days // 7 + 1
)


assert delivered["delivered_minutes"].notna().all()

delivered["on_time"] = (
    delivered["delivered_minutes"]
    <= delivered["promised_minutes"]
)


delivered = delivered.merge(
    experiment[["customer_id", "experiment_group"]],
    on="customer_id",
    how="left",
    validate="many_to_one"
)


delivered = delivered.merge(
    stores[["store_id", "night_enabled"]],
    on="store_id",
    how="left",
    validate="many_to_one"
)


assert delivered["order_id"].is_unique
assert not delivered["is_test"].any()
assert delivered["status"].eq("DELIVERED").all()
assert delivered["experiment_group"].notna().all()
assert delivered["night_enabled"].notna().all()


Path("output").mkdir(exist_ok=True)

delivered.to_csv(
    "output/cleaned_orders.csv",
    index=False
)

pd.DataFrame(quality_report).to_csv(
    "output/data_quality_report.csv",
    index=False
)


print("=" * 60)
print("ZIPTO - DATA CLEANING COMPLETED")
print("=" * 60)

print("Raw records:", raw_count)
print("Exact duplicates removed:", exact_duplicates)
print("Additional duplicates removed:",
      additional_duplicates)

print("Total duplicates removed:",
      exact_duplicates + additional_duplicates)

print("City names corrected:", city_fixed)
print("Raw UTC timestamps:", raw_utc)
print("Test orders removed:", test_removed)
print("Refund rows:", len(refunds))
print("Unmatched refund rows:", unmatched_refunds)
print("Cancelled orders removed:", cancelled_count)

print("\nFINAL DELIVERED ORDERS:", len(delivered))

print("\nOrders since launch:")
print(delivered[
    delivered["since_launch"]
]["hour_band"].value_counts())

print("\nCity-wise delivered orders:")
print(delivered["city"].value_counts())

print("\nData quality report:")
print(pd.DataFrame(quality_report).to_string(index=False))

print("\nCleaned files saved in output folder.")
