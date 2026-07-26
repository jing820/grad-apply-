"""RFM (Recency / Frequency / Monetary) customer segmentation.

Classic MIS/CRM analytics technique: score each customer on how
recently, how often, and how much they buy, then bucket them into
actionable marketing segments (Champions, Loyal, At Risk, ...).
"""
from __future__ import annotations

import datetime as dt

import pandas as pd
from sqlalchemy.engine import Engine

from analytics.data_access import load_order_lines


def _segment(row: pd.Series) -> str:
    r, f, m = row["R_score"], row["F_score"], row["M_score"]
    if r >= 4 and f >= 4 and m >= 4:
        return "Champions"
    if r >= 3 and f >= 3:
        return "Loyal Customers"
    if r >= 4 and f <= 2:
        return "New Customers"
    if r <= 2 and f >= 3:
        return "At Risk"
    if r <= 2 and f <= 2 and m <= 2:
        return "Lost"
    return "Needs Attention"


def compute_rfm(engine: Engine, reference_date: dt.date | None = None) -> pd.DataFrame:
    df = load_order_lines(engine)
    if df.empty:
        return pd.DataFrame(
            columns=["customer_id", "recency_days", "frequency", "monetary",
                     "R_score", "F_score", "M_score", "segment"]
        )

    ref_date = pd.Timestamp(reference_date or df["order_date"].max().date() + dt.timedelta(days=1))

    per_order = df.groupby(["customer_id", "order_id"]).agg(
        order_date=("order_date", "first"),
        order_total=("line_total", "sum"),
    ).reset_index()

    rfm = per_order.groupby("customer_id").agg(
        recency_days=("order_date", lambda s: (ref_date - s.max()).days),
        frequency=("order_id", "nunique"),
        monetary=("order_total", "sum"),
    ).reset_index()

    rfm["R_score"] = pd.qcut(rfm["recency_days"], 5, labels=[5, 4, 3, 2, 1], duplicates="drop").astype(int)
    rfm["F_score"] = pd.qcut(rfm["frequency"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5], duplicates="drop").astype(int)
    rfm["M_score"] = pd.qcut(rfm["monetary"], 5, labels=[1, 2, 3, 4, 5], duplicates="drop").astype(int)
    rfm["segment"] = rfm.apply(_segment, axis=1)

    return rfm.sort_values("monetary", ascending=False).reset_index(drop=True)


def segment_summary(rfm: pd.DataFrame) -> pd.DataFrame:
    if rfm.empty:
        return pd.DataFrame(columns=["segment", "customers", "avg_monetary", "avg_frequency"])
    return (
        rfm.groupby("segment")
        .agg(customers=("customer_id", "count"), avg_monetary=("monetary", "mean"), avg_frequency=("frequency", "mean"))
        .round(2)
        .reset_index()
        .sort_values("avg_monetary", ascending=False)
    )
