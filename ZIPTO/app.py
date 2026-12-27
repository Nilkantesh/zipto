from advanced_analytics import render_advanced_analytics
from pathlib import Path
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go


st.set_page_config(
    page_title="ZIPTO | Executive Intelligence",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="collapsed"
)

mode = st.radio(
    "Workspace",
    [
        "ZIPTO Dashboard",
        "Upload & Analyse Data",
        "Advanced Analytics"
    ],
    horizontal=True
)

if mode == "Advanced Analytics":

    render_advanced_analytics()

    st.stop()

if mode == "Upload & Analyse Data":

    st.title("Upload & Analyse Data")
    st.write("Upload your own dataset to explore and analyse it.")

    uploaded_file = st.file_uploader(
        "Upload your dataset",
        type=["csv", "xlsx"],
        accept_multiple_files=False
    )

    if uploaded_file is not None:

        try:
            if uploaded_file.name.lower().endswith(".csv"):
                df = pd.read_csv(uploaded_file)
            else:
                df = pd.read_excel(uploaded_file)

        except Exception as e:
            st.error(f"Unable to read file: {e}")
            st.stop()

        st.success("Dataset uploaded successfully!")

        c1, c2, c3, c4 = st.columns(4)

        c1.metric("Total Rows", len(df))
        c2.metric("Total Columns", len(df.columns))
        c3.metric("Missing Values", int(df.isnull().sum().sum()))
        c4.metric("Duplicate Rows", int(df.duplicated().sum()))

        tab1, tab2, tab3, tab4 = st.tabs([
            "Data Preview",
            "Data Quality",
            "Statistics",
            "Visualization"
        ])

        with tab1:
            st.subheader("Dataset Preview")
            st.dataframe(df, use_container_width=True)

        with tab2:
            st.subheader("Data Quality Report")

            quality_report = pd.DataFrame({
                "Column": df.columns,
                "Data Type": df.dtypes.astype(str).values,
                "Missing Values": df.isnull().sum().values,
                "Unique Values": df.nunique().values
            })

            st.dataframe(
                quality_report,
                use_container_width=True
            )

            remove_duplicates = st.checkbox(
                "Remove duplicate rows"
            )

            remove_missing = st.checkbox(
                "Remove rows containing missing values"
            )

            cleaned_df = df.copy()

            if remove_duplicates:
                cleaned_df = cleaned_df.drop_duplicates()

            if remove_missing:
                cleaned_df = cleaned_df.dropna()

            st.write("Rows after cleaning:", len(cleaned_df))

            st.dataframe(
                cleaned_df.head(100),
                use_container_width=True
            )

            st.download_button(
                "Download Cleaned Dataset",
                cleaned_df.to_csv(index=False),
                file_name="ZIPTO_cleaned_data.csv",
                mime="text/csv"
            )

        with tab3:
            st.subheader("Descriptive Statistics")

            if not df.empty and len(df.columns) > 0:
                st.dataframe(
                    df.describe(include="all"),
                    use_container_width=True
                )
            else:
                st.info("The dataset is empty.")

        with tab4:
            st.subheader("Interactive Visualization")

            numeric_columns = df.select_dtypes(
                include="number"
            ).columns.tolist()

            chart_type = st.selectbox(
                "Select Chart Type",
                ["Bar", "Line", "Scatter", "Histogram", "Pie"]
            )

            if numeric_columns:

                x = st.selectbox(
                    "Select X Axis",
                    df.columns.tolist()
                )

                y = st.selectbox(
                    "Select Y Axis",
                    numeric_columns
                )

                if chart_type == "Bar":
                    fig = px.bar(df, x=x, y=y)

                elif chart_type == "Line":
                    fig = px.line(df, x=x, y=y)

                elif chart_type == "Scatter":
                    fig = px.scatter(df, x=x, y=y)

                elif chart_type == "Histogram":
                    fig = px.histogram(df, x=x)

                else:
                    fig = px.pie(df, names=x, values=y)

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

            else:
                st.info("No numeric columns available.")

    else:
        st.info("Upload a CSV or Excel file to begin.")

    st.stop()

ROOT = Path(__file__).resolve().parent / "output"


GREEN = "#174b38"
ORANGE = "#c66b39"
LIME = "#a4bf68"
IVORY = "#f5f5ed"

st.markdown("""
<style>

.stApp {
    background: #f5f5ed;
    color: #243c30;
    color-scheme: light;
}

[data-testid="stHeader"] {
    background: #f5f5ed;
}

.block-container {
    max-width: 1440px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

.stApp h1,
.stApp h2,
.stApp h3,
.stApp p,
.stApp label {
    color: #174b38;
}

[data-testid="stMetric"] {
    background: white;
    border: 1px solid #dce3d7;
    border-radius: 16px;
    padding: 20px;
    min-height: 112px;
    box-shadow: 0 3px 12px rgba(0,0,0,0.03);
}

[data-testid="stMetricValue"] {
    color: #174b38;
    font-size: 29px;
    font-weight: 700;
}

[data-testid="stMetricLabel"] {
    color: #53665b;
}

[data-testid="stPlotlyChart"] {
    background: white;
    border-radius: 16px;
    padding: 8px;
}

[data-baseweb="select"] > div,
[data-baseweb="input"] {
    background: white;
    color: #174b38;
}

[data-testid="stRadio"] [role="radiogroup"] {
    background: #e5edcf;
    padding: 12px;
    border-radius: 12px;
    gap: 20px;
    flex-wrap: wrap;
}

.stDownloadButton button {
    background: #174b38;
    color: white;
    border: 0;
    border-radius: 8px;
}

.hero {
    background: #174b38;
    border-radius: 20px;
    padding: 32px;
    margin: 16px 0 24px;
    color: white;
}

.hero h1 {
    color: white !important;
    font-size: clamp(26px,4vw,46px);
    margin: 12px 0;
}

.hero p {
    color: #dcebb5 !important;
    margin: 0;
}

.brand {
    font-size: 42px;
    font-weight: 900;
    letter-spacing: -2px;
    color: #174b38;
}

</style>
""", unsafe_allow_html=True)


@st.cache_data
def load_data():

    names = [
        "orders_with_margin",
        "store_night_costs",
        "experiment_summary",
        "experiment_weekly",
        "experiment_significance",
        "business_answers",
        "data_quality_report"
    ]

    return [
        pd.read_csv(ROOT / f"{name}.csv")
        for name in names
    ]


try:

    (
        orders,
        stores,
        experiment,
        weekly,
        significance,
        answers,
        quality
    ) = load_data()

except FileNotFoundError as e:

    st.error(
        f"Missing analysis file: {e.filename}"
    )

    st.stop()


orders["date"] = pd.to_datetime(orders["date"])
stores["date"] = pd.to_datetime(stores["date"])

launch = pd.Timestamp("2026-09-28")
end = launch + pd.Timedelta(weeks=8)

post = orders[
    orders.date.ge(launch)
    & orders.date.lt(end)
].copy()

for frame in [post, stores]:

    frame["experiment_week"] = (
        (frame.date - launch).dt.days // 7 + 1
    )

def money(value):

    return f"₹{value:,.2f}"


def chart(fig):

    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(color=GREEN),
        margin=dict(
            l=24,
            r=24,
            t=58,
            b=24
        ),
        legend_title_text=""
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


def bar(data, **kwargs):

    return px.bar(
        data,
        color_discrete_sequence=[
            GREEN,
            ORANGE,
            LIME,
            "#779a8a"
        ],
        **kwargs
    )

st.markdown("""
<div class="brand">
    zipto<span style="color:#c66b39">.</span>
</div>

<small>
BUSINESS INTELLIGENCE / NIGHT OWL
</small>
""", unsafe_allow_html=True)


page = st.radio(
    "Navigation",
    [
        "Executive overview",
        "Economics",
        "Experiments",
        "Customers",
        "Business answers",
        "Data quality"
    ],
    horizontal=True,
    label_visibility="collapsed"
)


st.markdown("""
<div class="hero">

<p>
28 SEP — 22 NOV 2026 / EXECUTIVE REPORT
</p>

<h1>The midnight delivery dilemma.</h1>

<p>
Strong customer engagement.
Challenging economics.
</p>

</div>
""", unsafe_allow_html=True)


a, b, c, d = st.columns(4)

cities = a.multiselect(
    "City",
    sorted(post.city.unique()),
    default=sorted(post.city.unique())
)

bands = b.multiselect(
    "Hour band",
    ["Day", "Night"],
    default=["Day", "Night"]
)

weeks = c.slider(
    "Experiment week",
    1,
    8,
    (1, 8)
)

groups = d.multiselect(
    "Experiment group",
    ["control", "free_delivery"],
    default=["control", "free_delivery"]
)


f = post[
    post.city.isin(cities)
    & post.hour_band.isin(bands)
    & post.experiment_week.between(*weeks)
    & post.experiment_group.isin(groups)
].copy()


if "Night" in bands and len(groups) == 2:

    idle = stores[
        stores.city.isin(cities)
        & stores.experiment_week.between(*weeks)
        & stores.night_orders.eq(0)
    ]

else:

    idle = stores.iloc[:0]


idle_total = idle.fixed_cost.sum()

night = f[f.hour_band.eq("Night")]

repeat = night.groupby("customer_id").size()



if not f.empty:

    k = st.columns(3)

    k[0].metric(
        "Delivered orders",
        f"{len(f):,}"
    )

    k[1].metric(
        "Net GMV",
        f"₹{f.net_gmv.sum() / 1e7:.2f} Cr"
    )

    k[2].metric(
        "Average basket",
        money(f.gmv.mean())
    )

    k = st.columns(3)

    k[0].metric(
        "Contribution / order",
        money(
            (
                f.contribution_margin.sum()
                - idle_total
            ) / len(f)
        )
    )

    k[1].metric(
        "Night repeat rate",
        f"{repeat.ge(2).mean()*100:.2f}%"
        if len(repeat) else "N/A"
    )

    k[2].metric(
        "On-time delivery",
        f"{f.on_time.mean()*100:.2f}%"
    )

    st.caption(
        "KPIs reflect selected filters. "
        "Night repeat rate is measured among "
        "night customers within the selected period."
    )

else:

    st.warning(
        "No orders match the selected filters."
    )


if page in [
    "Executive overview",
    "Economics",
    "Customers"
] and f.empty:

    st.stop()


if page == "Executive overview":

    st.header("Performance at a glance")

    city = f.groupby(
        "city",
        as_index=False
    ).agg(
        orders=("order_id", "count"),
        net_gmv=("net_gmv", "sum")
    )

    a, b = st.columns([3, 2])

    with a:

        chart(
            bar(
                city,
                x="net_gmv",
                y="city",
                orientation="h",
                title="Net GMV by city",
                text_auto=".3s"
            )
        )

    with b:

        mix = f.groupby(
            "hour_band",
            as_index=False
        ).size()

        chart(
            px.pie(
                mix,
                names="hour_band",
                values="size",
                hole=0.72,
                title="Order mix",
                color_discrete_sequence=[
                    GREEN,
                    ORANGE
                ]
            )
        )


    trend = f.groupby(
        ["experiment_week", "hour_band"],
        as_index=False
    ).size()

    chart(
        px.line(
            trend,
            x="experiment_week",
            y="size",
            color="hour_band",
            markers=True,
            title="Weekly demand",
            color_discrete_sequence=[
                GREEN,
                ORANGE
            ],
            labels={"size": "Orders"}
        )
    )


    hourly = f.groupby(
        "hour",
        as_index=False
    ).size()

    chart(
        bar(
            hourly,
            x="hour",
            y="size",
            title="Demand by hour (IST)",
            labels={"size": "Orders"}
        )
    )


    st.subheader("Store drill-down")

    city_pick = st.selectbox(
        "Inspect city",
        sorted(f.city.unique())
    )

    detail = f[
        f.city.eq(city_pick)
    ].groupby(
        ["store_id", "hour_band"],
        as_index=False
    ).agg(
        orders=("order_id", "count"),
        net_gmv=("net_gmv", "sum"),
        margin=("contribution_margin", "sum")
    )

    detail["margin_per_order"] = (
        detail.margin / detail.orders
    )

    st.dataframe(
        detail.round(2),
        hide_index=True,
        use_container_width=True
    )


    st.markdown(
        "### Executive recommendation — Full study"
    )

    st.info(
        "Redesign rather than expand blanket "
        "free delivery. Bengaluru is closest "
        "to break-even, while promotional lift "
        "fades by week eight."
    )

elif page == "Economics":

    st.header("The economics of delivery")

    m = f.groupby(
        ["city", "hour_band"],
        as_index=False
    ).agg(
        orders=("order_id", "count"),
        revenue=("net_revenue", "sum"),
        rider=("rider_cost_per_order", "sum"),
        packaging=("packaging_cost", "sum"),
        store=("allocated_store_cost", "sum"),
        margin=("contribution_margin", "sum")
    )

    m["idle"] = (
        m.city.map(
            idle.groupby("city").fixed_cost.sum()
        )
        .fillna(0)
        .where(m.hour_band.eq("Night"), 0)
    )

    m["margin"] -= m["idle"]

    m["margin_per_order"] = (
        m.margin / m.orders
    )


    fig = bar(
        m,
        x="city",
        y="margin_per_order",
        color="hour_band",
        barmode="group",
        text_auto=".2f",
        title="Contribution per order by city"
    )

    fig.add_hline(
        y=0,
        line_color=GREEN
    )

    chart(fig)


    fig = go.Figure(
        go.Waterfall(
            measure=[
                "absolute",
                "relative",
                "relative",
                "relative",
                "total"
            ],

            x=[
                "Revenue",
                "Riders",
                "Packaging",
                "Stores",
                "Contribution"
            ],

            y=[
                f.net_revenue.sum(),
                -f.rider_cost_per_order.sum(),
                -f.packaging_cost.sum(),
                -f.allocated_store_cost.sum()
                - idle_total,
                0
            ],

            increasing={
                "marker": {"color": GREEN}
            },

            decreasing={
                "marker": {"color": ORANGE}
            },

            totals={
                "marker": {"color": LIME}
            }
        )
    )

    fig.update_layout(
        title="Revenue to contribution"
    )

    chart(fig)


    st.subheader("Detailed unit economics")

    st.dataframe(
        m.round(2),
        hide_index=True,
        use_container_width=True
    )

    st.caption(
        "Shared store costs are allocated to "
        "orders. Group-specific margins are "
        "not incremental causal costs. "
        "The current dataset contains no "
        "idle store-nights."
    )



elif page == "Experiments":

    st.header("Does free delivery work?")

    st.caption(
        "Full randomized experiment, "
        "independent of toolbar filters."
    )

    e = experiment.set_index(
        "experiment_group"
    )

    a, b, c = st.columns(3)

    a.metric(
        "Assigned users",
        f"{e.assigned_users.sum():,}"
    )

    lift = (
        e.loc["free_delivery", "orders_per_user"]
        / e.loc["control", "orders_per_user"]
        - 1
    ) * 100

    b.metric(
        "Frequency lift",
        f"{lift:.2f}%"
    )

    margin_change = (
        e.loc["free_delivery", "margin_per_user"]
        - e.loc["control", "margin_per_user"]
    )

    c.metric(
        "Margin change / user",
        money(margin_change)
    )


    fig = px.area(
        weekly,
        x="experiment_week",
        y="lift_pct",
        markers=True,
        title="The promotion loses momentum",
        color_discrete_sequence=[GREEN],
        labels={"lift_pct": "Lift (%)"}
    )

    fig.add_hline(
        y=0,
        line_dash="dash",
        line_color=ORANGE
    )

    chart(fig)


    a, b = st.columns(2)

    with a:

        chart(
            bar(
                experiment,
                x="experiment_group",
                y="orders_per_user",
                title="Night orders per assigned user",
                text_auto=".4f"
            )
        )

    with b:

        chart(
            bar(
                experiment,
                x="experiment_group",
                y="margin_per_order",
                title="Margin per night order",
                text_auto=".2f"
            )
        )


    st.subheader("Experiment comparison")

    st.dataframe(
        experiment.round(4),
        hide_index=True,
        use_container_width=True
    )


    st.subheader("Statistical evidence")

    st.dataframe(
        significance,
        hide_index=True,
        use_container_width=True
    )

    st.caption(
        "Weekly novelty is descriptive. "
        "Confidence intervals and tests are "
        "customer-level or customer-bootstrap "
        "estimates."
    )


elif page == "Customers":

    st.header("Customer experience")

    a, b, c = st.columns(3)

    a.metric(
        "Unique customers",
        f"{f.customer_id.nunique():,}"
    )

    b.metric(
        "Night customers",
        f"{len(repeat):,}"
    )

    c.metric(
        "Repeat night customers",
        f"{repeat.ge(2).sum():,}"
    )


    if len(repeat):

        chart(
            px.pie(
                names=[
                    "One night order",
                    "Two or more"
                ],
                values=[
                    repeat.eq(1).sum(),
                    repeat.ge(2).sum()
                ],
                hole=0.7,
                title="Night repeat behaviour",
                color_discrete_sequence=[
                    ORANGE,
                    GREEN
                ]
            )
        )


    s = f.groupby(
        "hour_band",
        as_index=False
    ).agg(
        on_time=("on_time", "mean"),
        gmv=("gmv", "sum"),
        refunds=("refund_amount", "sum")
    )

    s["on_time_pct"] = (
        100 * s.on_time
    )

    s["refund_pct"] = (
        100 * s.refunds / s.gmv
    )


    a, b = st.columns(2)

    with a:

        chart(
            bar(
                s,
                x="hour_band",
                y="on_time_pct",
                title="On-time delivery (%)",
                text_auto=".2f"
            )
        )

    with b:

        chart(
            bar(
                s,
                x="hour_band",
                y="refund_pct",
                title="Refunded GMV (%)",
                text_auto=".2f"
            )
        )


elif page == "Business answers":

    st.header("Twelve business questions")

    st.caption(
        "Full required analysis periods, "
        "independent of filters."
    )

    for _, r in answers.iterrows():

        with st.expander(
            f"Q{r.question_number}. {r.question}"
        ):

            st.text(r.answer)

            st.markdown(
                "**Reproducible SQL query**"
            )

            st.code(
                r.sql_query,
                language="sql"
            )


    st.download_button(
        "Download answers",
        answers.to_csv(index=False),
        file_name="ZIPTO_answers.csv",
        mime="text/csv"
    )


elif page == "Data quality":

    st.header("Trust in the numbers")

    a, b, c = st.columns(3)

    a.metric(
        "Raw records",
        "340,249"
    )

    b.metric(
        "Clean delivered orders",
        "316,981"
    )

    c.metric(
        "Duplicates removed",
        "3,702"
    )


    chart(
        bar(
            quality,
            x="rows_affected",
            y="issue",
            orientation="h",
            title="Cleaning audit",
            text_auto=True
        )
    )

    st.dataframe(
        quality,
        hide_index=True,
        use_container_width=True
    )

    st.success(
        "All 10,005 cleaned refund "
        "transactions matched to delivered orders."
    )


    st.download_button(
        "Download audit",
        quality.to_csv(index=False),
        file_name="ZIPTO_quality.csv",
        mime="text/csv"
    )


st.divider()

st.download_button(
    "Export filtered orders",
    f.to_csv(index=False),
    file_name="ZIPTO_filtered_orders.csv",
    mime="text/csv"
)

