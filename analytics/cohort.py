"""Cohort retention analysis.

Groups customers by the month they signed up, then measures what
fraction of each cohort is still placing orders in subsequent months.
A standard technique for evaluating customer-lifecycle health.
"""
from __future__ import annotations

import pandas as pd
from sqlalchemy.engine import Engine

from analytics.data_access import load_order_lines


def compute_cohort_retention(engine: Engine) -> pd.DataFrame:
    df = load_order_lines(engine)
    if df.empty:
        return pd.DataFrame()

    df["cohort_month"] = df["signup_date"].dt.to_period("M")
    df["order_month"] = df["order_date"].dt.to_period("M")
    df["period_number"] = (
        (df["order_month"] - df["cohort_month"]).apply(lambda p: p.n)
    )

    cohort_data = (
        df.groupby(["cohort_month", "period_number"])["customer_id"]
        .nunique()
        .reset_index()
    )
    cohort_pivot = cohort_data.pivot(index="cohort_month", columns="period_number", values="customer_id")

    # Cohort size = every customer in that signup month who ever placed a
    # completed order (not just those active in period 0), so a cohort
    # whose first purchase lands after its signup month is still counted.
    cohort_sizes = df.groupby("cohort_month")["customer_id"].nunique().reindex(cohort_pivot.index)
    retention = cohort_pivot.divide(cohort_sizes, axis=0).round(3)
    retention.index = retention.index.astype(str)
    return retention
