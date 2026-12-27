
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from pathlib import Path
from scipy import stats

ROOT = Path(__file__).resolve().parent

GREEN = "#174B38"
ORANGE = "#C66B39"

LAUNCH = pd.Timestamp("2026-09-28")


@st.cache_data
def load_advanced_data():

    orders = pd.read_csv(
        ROOT / "output/orders_with_margin.csv",
        parse_dates=["date"]
    )

    return orders


def render_advanced_analytics():

    st.title("ZIPTO | Advanced Analytics")

    try:
        orders = load_advanced_data()

    except FileNotFoundError:
        st.error("The analysis dataset is missing.")
        return

    post = orders[
        orders["date"].ge(LAUNCH)
        & orders["date"].lt(
            LAUNCH + pd.Timedelta(weeks=8)
        )
    ].copy()

    pre = orders[orders["date"] < LAUNCH].copy()

    night = post[post["hour_band"] == "Night"]
    day = post[post["hour_band"] == "Day"]

    if night.empty:
        st.warning("No night orders available.")
        return

    tab1, tab2, tab3 = st.tabs([
        "Customer Behaviour",
        "Demand Forecast",
        "Ask the Data"
    ])

    with tab1:

        st.header("Do night users order more during the day?")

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

        columns = [
            "day_orders",
            "day_gmv",
            "day_margin"
        ]

        customers[columns] = (
            customers[columns].fillna(0)
        )

        customers["change"] = (
            customers["day_orders"]
            - customers["pre_day_orders"]
        )

        summary = customers.groupby(
            "customer_type"
        ).agg(
            customers=("customer_id", "count"),
            before_launch=("pre_day_orders", "mean"),
            after_launch=("day_orders", "mean"),
            change=("change", "mean"),
            day_gmv=("day_gmv", "mean"),
            day_margin=("day_margin", "mean")
        )

        st.subheader("Customer Comparison")

        st.dataframe(
            summary.round(2),
            use_container_width=True
        )

        night_avg = summary.loc[
            "Night Users", "after_launch"
        ]

        day_avg = summary.loc[
            "Day-Only Users", "after_launch"
        ]

        a, b, c = st.columns(3)

        a.metric("Night Users", f"{len(night_users):,}")

        b.metric(
            "Day Orders per Night User",
            f"{night_avg:.2f}"
        )

        c.metric(
            "Day Orders per Day-Only User",
            f"{day_avg:.2f}"
        )

        comparison = summary.reset_index().melt(
            id_vars="customer_type",
            value_vars=[
                "before_launch",
                "after_launch"
            ],
            var_name="period",
            value_name="orders_per_user"
        )

        fig = px.bar(
            comparison,
            x="customer_type",
            y="orders_per_user",
            color="period",
            barmode="group",
            text_auto=".2f",
            title="Daytime Orders Before and After Launch",
            color_discrete_sequence=[GREEN, ORANGE]
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        treatment = customers.loc[
            customers["customer_type"] == "Night Users",
            "change"
        ]

        control = customers.loc[
            customers["customer_type"] == "Day-Only Users",
            "change"
        ]

        test = stats.ttest_ind(
            treatment,
            control,
            equal_var=False
        )

        ci = test.confidence_interval()

        st.write("Difference in pre/post changes:",
                 round(treatment.mean() - control.mean(), 4))

        st.write("P-value:", f"{test.pvalue:.4g}")

        st.write(
            "95% confidence interval:",
            f"{ci.low:.3f} to {ci.high:.3f}"
        )

        if day_avg > 0:

            difference = (
                night_avg / day_avg - 1
            ) * 100

            st.info(
                f"Night users recorded {difference:+.2f}% "
                "different daytime order frequency "
                "compared with day-only users."
            )

        st.caption(
            "This is an observational comparison of "
            "post-launch active customers. It does not "
            "prove that night delivery caused a change."
        )

        st.subheader("Randomized Experiment: Daytime Spillover")

        assignment_path = (
            ROOT / "data/experiment_assignment.csv"
        )

        if assignment_path.exists():

            assignment = pd.read_csv(assignment_path)

            assignment["day_orders"] = (
                assignment["customer_id"]
                .map(day.groupby("customer_id").size())
                .fillna(0)
            )

            spillover = assignment.groupby(
                "experiment_group"
            )["day_orders"].agg(
                ["count", "mean", "sum"]
            )

            st.dataframe(spillover.round(4))

            t = assignment.loc[
                assignment["experiment_group"]
                == "free_delivery",
                "day_orders"
            ]

            c = assignment.loc[
                assignment["experiment_group"]
                == "control",
                "day_orders"
            ]

            result = stats.ttest_ind(
                t, c, equal_var=False
            )

            interval = result.confidence_interval()

            st.write(
                "Daytime orders per assigned user difference:",
                round(t.mean() - c.mean(), 4)
            )

            st.write("P-value:", f"{result.pvalue:.4g}")

            st.write(
                "95% confidence interval:",
                f"{interval.low:.4f} to {interval.high:.4f}"
            )

        else:

            st.caption(
                "Assignment data is unavailable. "
                "Randomized daytime spillover testing "
                "requires experiment_assignment.csv."
            )

        st.download_button(
            "Download Customer Analysis",
            summary.to_csv(),
            file_name="customer_behaviour.csv",
            mime="text/csv"
        )

    with tab2:

        st.header("Four-Week Night Demand Forecast")

        weekly = (
            night.groupby(
                (night["date"] - LAUNCH).dt.days // 7 + 1
            )
            .size()
            .reindex(range(1, 9), fill_value=0)
            .astype(float)
        )

        actual = weekly.to_numpy()

        errors_naive = []
        errors_average = []

        for i in range(4, len(actual)):

            naive_prediction = actual[i - 1]

            average_prediction = np.mean(
                actual[i - 4:i]
            )

            errors_naive.append(
                abs(actual[i] - naive_prediction)
            )

            errors_average.append(
                abs(actual[i] - average_prediction)
            )

        naive_mae = np.mean(errors_naive)

        average_mae = np.mean(errors_average)

        if average_mae <= naive_mae:

            method = "Four-week moving average"

            prediction = np.mean(actual[-4:])

            mae = average_mae

        else:

            method = "Last-week baseline"

            prediction = actual[-1]

            mae = naive_mae

        future_weeks = pd.date_range(
            LAUNCH + pd.Timedelta(weeks=8),
            periods=4,
            freq="7D"
        )

        forecast = pd.DataFrame({
            "week_start": future_weeks,
            "predicted_orders": [
                round(prediction)
            ] * 4
        })

        history = pd.DataFrame({
            "week_start": pd.date_range(
                LAUNCH,
                periods=8,
                freq="7D"
            ),
            "orders": actual,
            "type": "Historical"
        })

        future = forecast.rename(
            columns={"predicted_orders": "orders"}
        )

        future["type"] = "Forecast"

        combined = pd.concat(
            [history, future],
            ignore_index=True
        )

        a, b, c = st.columns(3)

        a.metric(
            "Forecast Next 4 Weeks",
            f"{forecast['predicted_orders'].sum():,}"
        )

        b.metric(
            "Weekly Demand",
            f"{prediction:,.0f}"
        )

        c.metric(
            "Backtest MAE",
            f"{mae:,.0f} orders"
        )

        fig = px.line(
            combined,
            x="week_start",
            y="orders",
            color="type",
            markers=True,
            line_dash="type",
            title="Historical and Forecast Night Orders",
            color_discrete_map={
                "Historical": GREEN,
                "Forecast": ORANGE
            }
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.subheader("Forecast Results")

        st.dataframe(
            forecast,
            hide_index=True,
            use_container_width=True
        )

        validation = pd.DataFrame({
            "Model": [
                "Last-week baseline",
                "Four-week moving average"
            ],
            "Backtest MAE": [
                naive_mae,
                average_mae
            ]
        })

        st.dataframe(
            validation.round(2),
            hide_index=True
        )

        st.success(f"Selected model: {method}")

        st.caption(
            "Models are compared using chronological "
            "one-week-ahead predictions for weeks 5-8. "
            "Only eight post-launch observations are "
            "available, so this is a simple planning "
            "baseline rather than a reliable long-term forecast. "
            "No calibrated prediction interval is estimated."
        )

        st.download_button(
            "Download Demand Forecast",
            forecast.to_csv(index=False),
            file_name="night_demand_forecast.csv",
            mime="text/csv"
        )

    with tab3:

        st.header("Ask the Data")

        st.caption(
            "Ask a supported business question. "
            "Answers are calculated from the dataset "
            "using rule-based logic, not a generative AI model."
        )

        examples = [
            "How many night orders?",
            "What is the night repeat rate?",
            "What is the night AOV?",
            "What is the night on-time percentage?",
            "What is the night refund rate?",
            "Which city has the worst night margin?",
            "Are night deliveries profitable?",
            "What is the free delivery lift?",
            "What is the four-week demand forecast?"
        ]

        selected = st.selectbox(
            "Example questions",
            ["Choose a question"] + examples
        )

        question = st.text_input(
            "Or enter your own question"
        )

        if st.button("Ask ZIPTO"):

            q = (
                question.strip()
                or selected
            ).lower()

            if not q or q == "choose a question":

                st.warning("Please enter a question.")

            else:

                with st.chat_message("user"):
                    st.write(q)

                with st.chat_message("assistant"):

                    response = ""

                    idle = pd.read_csv(
                        ROOT / "output/store_night_costs.csv"
                    )

                    idle = idle[
                        idle["night_orders"] == 0
                    ]

                    night_margin = (
                        night["contribution_margin"].sum()
                        - idle["fixed_cost"].sum()
                    )

                    if "forecast" in q:

                        response = (
                            f"The four-week baseline forecast "
                            f"is {forecast['predicted_orders'].sum():,} "
                            f"night orders, using {method}."
                        )

                    elif "repeat" in q and "night" in q:

                        counts = night.groupby(
                            "customer_id"
                        ).size()

                        repeat = counts.ge(2).mean() * 100

                        response = (
                            f"The night repeat rate is {repeat:.2f}%."
                        )

                    elif "aov" in q and "night" in q:

                        response = (
                            f"Night AOV is Rs. "
                            f"{night['gmv'].mean():,.2f}."
                        )

                    elif "on-time" in q and "night" in q:

                        rate = night["on_time"].mean() * 100

                        response = (
                            f"{rate:.2f}% of night orders "
                            "were delivered on time."
                        )

                    elif "refund" in q and "night" in q:

                        rate = (
                            night["refund_amount"].sum()
                            / night["gmv"].sum()
                        ) * 100

                        response = (
                            f"The night refund rate is {rate:.2f}%."
                        )

                    elif (
                        "city" in q
                        and "night" in q
                        and "worst" in q
                    ):

                        city = night.groupby("city").agg(
                            margin=("contribution_margin", "sum"),
                            orders=("order_id", "count")
                        )

                        idle_city = (
                            idle.groupby("city")["fixed_cost"].sum()
                        )

                        city["margin"] -= (
                            city.index.map(idle_city)
                            .fillna(0)
                        )

                        city["per_order"] = (
                            city["margin"] / city["orders"]
                        )

                        worst = city["per_order"].idxmin()

                        response = (
                            f"{worst} has the lowest night "
                            f"contribution margin at Rs. "
                            f"{city.loc[worst, 'per_order']:.2f} "
                            "per order."
                        )

                    elif "free delivery" in q and "lift" in q:

                        exp = pd.read_csv(
                            ROOT / "output/experiment_summary.csv"
                        ).set_index("experiment_group")

                        lift = (
                            exp.loc["free_delivery", "orders_per_user"]
                            / exp.loc["control", "orders_per_user"]
                            - 1
                        ) * 100

                        response = (
                            f"Free delivery increased night orders "
                            f"per assigned user by {lift:.2f}%."
                        )

                    elif "night" in q and "profitable" in q:

                        response = (
                            f"Night delivery recorded total "
                            f"contribution of Rs. {night_margin:,.2f}, "
                            f"or Rs. {night_margin / len(night):.2f} "
                            "per order."
                        )

                    elif "how many night orders" in q:

                        response = (
                            f"ZIPTO delivered {len(night):,} "
                            "night orders during the eight "
                            "post-launch weeks."
                        )

                    else:

                        response = (
                            "This question is not currently supported. "
                            "Please select one of the example questions."
                        )

                    st.write(response)

                    st.caption(
                        "Source: ZIPTO competition analysis"
                    )
