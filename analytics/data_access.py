"""Shared data-loading helpers: flatten the normalized schema into
a single order-line fact table for pandas-based analysis."""
from __future__ import annotations

import pandas as pd
from sqlalchemy.engine import Engine

ORDER_LINES_SQL = """
SELECT
    o.order_id,
    o.customer_id,
    o.order_date,
    o.status,
    oi.product_id,
    p.product_name,
    p.category,
    oi.quantity,
    oi.unit_price,
    (oi.quantity * oi.unit_price) AS line_total,
    c.signup_date,
    c.city,
    c.gender
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
JOIN products p ON p.product_id = oi.product_id
JOIN customers c ON c.customer_id = o.customer_id
"""


def load_order_lines(engine: Engine) -> pd.DataFrame:
    df = pd.read_sql(ORDER_LINES_SQL, engine, parse_dates=["order_date", "signup_date"])
    return df[df["status"] == "completed"].copy()
