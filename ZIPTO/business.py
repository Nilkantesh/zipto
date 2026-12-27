
import duckdb
import pandas as pd
from pathlib import Path

con = duckdb.connect()

con.execute("""
CREATE VIEW orders AS
SELECT * FROM read_csv_auto(
    'output/orders_with_margin.csv'
)
""")

con.execute("""
CREATE VIEW raw_orders AS
SELECT * FROM read_csv_auto(
    'data/orders.csv',
    all_varchar = true
)
""")

con.execute("""
CREATE VIEW experiment AS
SELECT * FROM read_csv_auto(
    'data/experiment_assignment.csv'
)
""")

con.execute("""
CREATE VIEW economics AS
SELECT * FROM read_csv_auto(
    'output/unit_economics_summary.csv'
)
""")

con.execute("""
CREATE VIEW quality AS
SELECT * FROM read_csv_auto(
    'output/data_quality_report.csv'
)
""")

con.execute("""
CREATE VIEW post_launch AS
SELECT *
FROM orders
WHERE since_launch = true
""")

questions = [

(
    "Total cleaned delivered orders",
    """
    SELECT COUNT(*) AS delivered_orders
    FROM orders
    """
),

(
    "Net GMV by city since launch",
    """
    SELECT
        city,
        ROUND(SUM(net_gmv), 2) AS net_gmv,
        RANK() OVER (
            ORDER BY SUM(net_gmv) DESC
        ) AS city_rank
    FROM post_launch
    GROUP BY city
    ORDER BY city_rank
    """
),

(
    "Percentage of night orders",
    """
    SELECT
        COUNT(*) AS total_orders,
        COUNT(*) FILTER (
            WHERE hour_band = 'Night'
        ) AS night_orders,
        ROUND(
            100.0 * COUNT(*) FILTER (
                WHERE hour_band = 'Night'
            ) / COUNT(*), 2
        ) AS night_percentage
    FROM post_launch
    """
),

(
    "Night and day average order value",
    """
    SELECT
        hour_band,
        ROUND(AVG(gmv), 2) AS aov
    FROM post_launch
    GROUP BY hour_band
    ORDER BY hour_band
    """
),

(
    "Night and day on-time percentage",
    """
    SELECT
        hour_band,
        ROUND(
            100.0 * AVG(
                CASE
                    WHEN delivered_minutes
                         <= promised_minutes
                    THEN 1.0
                    ELSE 0.0
                END
            ), 2
        ) AS on_time_percentage
    FROM post_launch
    GROUP BY hour_band
    ORDER BY hour_band
    """
),

(
    "Night and day contribution margin",
    """
    SELECT
        hour_band,
        SUM(orders) AS total_orders,
        ROUND(SUM(total_margin), 2)
            AS total_margin,
        ROUND(
            SUM(total_margin) / SUM(orders), 2
        ) AS margin_per_order
    FROM economics
    GROUP BY hour_band
    ORDER BY hour_band
    """
),

(
    "Most loss-making city at night",
    """
    SELECT
        city,
        ROUND(margin_per_order, 2)
            AS margin_per_order
    FROM economics
    WHERE hour_band = 'Night'
    ORDER BY margin_per_order ASC
    LIMIT 1
    """
),

(
    "Night customer repeat rate",
    """
    WITH customer_orders AS (
        SELECT
            customer_id,
            COUNT(*) AS night_orders
        FROM post_launch
        WHERE hour_band = 'Night'
        GROUP BY customer_id
    )
    SELECT
        COUNT(*) AS night_customers,
        COUNT(*) FILTER (
            WHERE night_orders >= 2
        ) AS repeat_customers,
        ROUND(
            100.0 * COUNT(*) FILTER (
                WHERE night_orders >= 2
            ) / COUNT(*), 2
        ) AS repeat_rate
    FROM customer_orders
    """
),

(
    "Night and day refund rate",
    """
    SELECT
        hour_band,
        ROUND(SUM(gmv), 2) AS gmv,
        ROUND(SUM(refund_amount), 2)
            AS refunded_gmv,
        ROUND(
            100.0 * SUM(refund_amount)
            / SUM(gmv), 2
        ) AS refund_rate
    FROM post_launch
    GROUP BY hour_band
    ORDER BY hour_band
    """
),

(
    "Duplicate rows removed",
    """
    SELECT SUM(rows_affected)
        AS duplicates_removed
    FROM quality
    WHERE issue IN (
        'Exact duplicates',
        'Additional duplicate IDs'
    )
    """
),

(
    "Raw rows with UTC timestamps",
    """
    SELECT COUNT(*) AS utc_rows
    FROM raw_orders
    WHERE created_at LIKE '%Z'
    """
),

(
    "Experiment night orders per assigned user",
    """
    WITH user_orders AS (
        SELECT
            customer_id,
            COUNT(*) AS night_orders
        FROM post_launch
        WHERE hour_band = 'Night'
        GROUP BY customer_id
    ),
    group_stats AS (
        SELECT
            e.experiment_group,
            COUNT(*) AS assigned_users,
            SUM(COALESCE(u.night_orders, 0))
                AS total_night_orders,
            AVG(COALESCE(u.night_orders, 0))
                AS orders_per_user
        FROM experiment e
        LEFT JOIN user_orders u
            ON e.customer_id = u.customer_id
        GROUP BY e.experiment_group
    )
    SELECT
        experiment_group,
        assigned_users,
        total_night_orders,
        ROUND(orders_per_user, 6)
            AS orders_per_user,
        ROUND(
            100.0 * (
                orders_per_user /
                MAX(
                    CASE
                        WHEN experiment_group = 'control'
                        THEN orders_per_user
                    END
                ) OVER () - 1
            ), 2
        ) AS lift_vs_control_pct
    FROM group_stats
    ORDER BY experiment_group
    """
)

]

answers = []
sql_queries = []

for number, (question, query) in enumerate(
    questions, start=1
):
    result = con.execute(query).df()

    print("\n" + "=" * 60)
    print(f"Q{number}. {question}")
    print("=" * 60)
    print(result.to_string(index=False))

    answers.append({
        "question_number": number,
        "question": question,
        "answer": result.to_string(index=False),
        "sql_query": query.strip()
    })

    sql_queries.append(
        f"-- Q{number}. {question}\n"
        + query.strip() + ";\n"
    )

Path("output").mkdir(exist_ok=True)

pd.DataFrame(answers).to_csv(
    "output/business_answers.csv",
    index=False
)

setup_sql = """
CREATE VIEW orders AS
SELECT * FROM read_csv_auto(
    'output/orders_with_margin.csv'
);

CREATE VIEW raw_orders AS
SELECT * FROM read_csv_auto(
    'data/orders.csv', all_varchar = true
);

CREATE VIEW experiment AS
SELECT * FROM read_csv_auto(
    'data/experiment_assignment.csv'
);

CREATE VIEW economics AS
SELECT * FROM read_csv_auto(
    'output/unit_economics_summary.csv'
);

CREATE VIEW quality AS
SELECT * FROM read_csv_auto(
    'output/data_quality_report.csv'
);

CREATE VIEW post_launch AS
SELECT * FROM orders
WHERE since_launch = true;
"""

with open(
    "output/business_queries.sql",
    "w",
    encoding="utf-8"
) as f:
    f.write(setup_sql + "\n")
    f.write("\n".join(sql_queries))

print("\n" + "=" * 60)
print("ALL 12 BUSINESS QUESTIONS COMPLETED")
print("Saved: output/business_answers.csv")
print("Saved: output/business_queries.sql")
print("=" * 60)

con.close()
