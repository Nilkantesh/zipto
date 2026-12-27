
import pandas as pd
import numpy as np
from scipy import stats
from pathlib import Path

orders = pd.read_csv("output/orders_with_margin.csv")

pre = orders[~orders["since_launch"]].copy()
post = orders[orders["since_launch"]].copy()

night = post[post["hour_band"] == "Night"]
day = post[post["hour_band"] == "Day"]

night_users = set(night["customer_id"])

customers = pd.DataFrame({
    "customer_id": post["customer_id"].unique()
})

customers["customer_type"] = np.where(
    customers["customer_id"].isin(night_users),
    "Night Users",
    "Day-Only Users"
)

pre_day = (
    pre[pre["hour_band"] == "Day"]
    .groupby("customer_id")
    .size()
)

post_day = day.groupby("customer_id").agg(
    day_orders=("order_id", "count"),
    day_gmv=("gmv", "sum"),
    day_margin=("contribution_margin", "sum")
)

customers["pre_day_orders"] = (
    customers["customer_id"]
    .map(pre_day)
    .fillna(0)
)

customers = customers.merge(
    post_day,
    on="customer_id",
    how="left"
)

cols = ["day_orders", "day_gmv", "day_margin"]

customers[cols] = customers[cols].fillna(0)

customers["change_in_day_orders"] = (
    customers["day_orders"]
    - customers["pre_day_orders"]
)

summary = customers.groupby("customer_type").agg(
    customers=("customer_id", "count"),
    pre_day_orders_per_user=("pre_day_orders", "mean"),
    post_day_orders_per_user=("day_orders", "mean"),
    average_change=("change_in_day_orders", "mean"),
    day_gmv_per_user=("day_gmv", "mean"),
    day_margin_per_user=("day_margin", "mean")
)

print("=" * 60)
print("ZIPTO - DAYTIME CUSTOMER BEHAVIOUR")
print("=" * 60)

print("\nCustomer comparison:")
print(summary.round(4).to_string())

night_avg = summary.loc[
    "Night Users", "post_day_orders_per_user"
]

day_avg = summary.loc[
    "Day-Only Users", "post_day_orders_per_user"
]

lift = (night_avg / day_avg - 1) * 100

print("\nDifference in daytime ordering (%):")
print(round(lift, 2))

night_change = customers.loc[
    customers["customer_type"] == "Night Users",
    "change_in_day_orders"
]

day_change = customers.loc[
    customers["customer_type"] == "Day-Only Users",
    "change_in_day_orders"
]

test = stats.ttest_ind(
    night_change,
    day_change,
    equal_var=False
)

ci = test.confidence_interval()

print("\nDifference in pre/post changes:")
print(round(night_change.mean() - day_change.mean(), 4))

print("P-value:", test.pvalue)
print("95% confidence interval:", ci)

# Randomized experiment: daytime spillover

assignment = pd.read_csv(
    "data/experiment_assignment.csv"
)

assignment["day_orders"] = (
    assignment["customer_id"]
    .map(day.groupby("customer_id").size())
    .fillna(0)
)

spillover = assignment.groupby(
    "experiment_group"
)["day_orders"].agg(["count", "mean", "sum"])

print("\nDaytime spillover by randomized group:")
print(spillover.round(4))

t = assignment.loc[
    assignment["experiment_group"] == "free_delivery",
    "day_orders"
]

c = assignment.loc[
    assignment["experiment_group"] == "control",
    "day_orders"
]

spillover_test = stats.ttest_ind(
    t, c, equal_var=False
)

spillover_ci = spillover_test.confidence_interval()

print("\nFree delivery effect on daytime orders:")
print("Difference per assigned user:", t.mean() - c.mean())
print("P-value:", spillover_test.pvalue)
print("95% CI:", spillover_ci)

Path("output").mkdir(exist_ok=True)

summary.to_csv("output/bonus_daytime_summary.csv")

spillover.to_csv("output/bonus_daytime_spillover.csv")

pd.DataFrame([{
    "daytime_order_difference_pct": lift,
    "pre_post_difference": night_change.mean() - day_change.mean(),
    "p_value": test.pvalue,
    "ci_lower": ci.low,
    "ci_upper": ci.high,
    "experiment_daytime_difference": t.mean() - c.mean(),
    "experiment_p_value": spillover_test.pvalue,
    "experiment_ci_lower": spillover_ci.low,
    "experiment_ci_upper": spillover_ci.high
}]).to_csv(
    "output/bonus_daytime_significance.csv",
    index=False
)

print("\nBONUS 1 COMPLETED")
