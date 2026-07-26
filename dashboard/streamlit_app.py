"""Business-intelligence dashboard for the Retail Insights platform.

Run:
    streamlit run dashboard/streamlit_app.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import streamlit as st

from analytics.cohort import compute_cohort_retention
from analytics.data_access import load_order_lines
from analytics.recommend import RecommendationEngine
from analytics.rfm import compute_rfm, segment_summary
from app.database import SessionLocal, engine
from app.models import Product

st.set_page_config(page_title="Retail Insights Dashboard", layout="wide")
st.title("📊 Retail Insights Dashboard")
st.caption("Management information system demo — customer analytics & product recommendations")

df = load_order_lines(engine)

if df.empty:
    st.warning("No data found. Run `python -m data.seed_data --reset` first.")
    st.stop()

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Revenue", f"${df['line_total'].sum():,.0f}")
col2.metric("Orders", f"{df['order_id'].nunique():,}")
col3.metric("Customers", f"{df['customer_id'].nunique():,}")
col4.metric("Avg Order Value", f"${df.groupby('order_id')['line_total'].sum().mean():,.2f}")

st.divider()

tab_sales, tab_rfm, tab_cohort, tab_reco = st.tabs(
    ["Sales Overview", "Customer Segmentation (RFM)", "Cohort Retention", "Recommendations"]
)

with tab_sales:
    left, right = st.columns(2)
    with left:
        st.subheader("Monthly Revenue Trend")
        monthly = df.set_index("order_date").resample("MS")["line_total"].sum()
        st.line_chart(monthly)
    with right:
        st.subheader("Revenue by Category")
        by_cat = df.groupby("category")["line_total"].sum().sort_values(ascending=False)
        st.bar_chart(by_cat)

    st.subheader("Top 10 Products by Revenue")
    top_products = (
        df.groupby(["product_id", "product_name"])["line_total"]
        .sum()
        .sort_values(ascending=False)
        .head(10)
        .reset_index()
    )
    st.dataframe(top_products, use_container_width=True)

with tab_rfm:
    rfm = compute_rfm(engine)
    st.subheader("Segment Overview")
    st.dataframe(segment_summary(rfm), use_container_width=True)

    st.subheader("Customers by Segment")
    st.bar_chart(rfm["segment"].value_counts())

    st.subheader("Customer-level RFM Table")
    st.dataframe(rfm, use_container_width=True, height=300)

with tab_cohort:
    st.subheader("Monthly Cohort Retention Heatmap")
    retention = compute_cohort_retention(engine)
    st.dataframe(
        retention.style.background_gradient(cmap="Blues", axis=None).format("{:.0%}", na_rep=""),
        use_container_width=True,
    )

with tab_reco:
    engine_reco = RecommendationEngine(engine)
    session = SessionLocal()
    products = session.query(Product).all()
    customers_ids = sorted(df["customer_id"].unique().tolist())
    session.close()

    left, right = st.columns(2)
    with left:
        st.subheader("Product → Similar Products")
        product_choice = st.selectbox(
            "Choose a product", products, format_func=lambda p: f"{p.product_id} · {p.product_name}"
        )
        if product_choice:
            similar = engine_reco.similar_products(product_choice.product_id)
            st.dataframe(pd.DataFrame(similar), use_container_width=True)

    with right:
        st.subheader("Customer → Recommended Products")
        customer_choice = st.selectbox("Choose a customer ID", customers_ids)
        if customer_choice:
            recs = engine_reco.recommend_for_customer(customer_choice)
            st.dataframe(pd.DataFrame(recs), use_container_width=True)
