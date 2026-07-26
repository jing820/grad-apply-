from __future__ import annotations

from fastapi import APIRouter, Depends

from analytics.cohort import compute_cohort_retention
from analytics.recommend import RecommendationEngine
from analytics.rfm import compute_rfm, segment_summary
from app.database import engine

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/rfm")
def get_rfm():
    rfm = compute_rfm(engine)
    return rfm.to_dict(orient="records")


@router.get("/rfm/summary")
def get_rfm_summary():
    rfm = compute_rfm(engine)
    return segment_summary(rfm).to_dict(orient="records")


@router.get("/cohort-retention")
def get_cohort_retention():
    retention = compute_cohort_retention(engine)
    retention.columns = [str(c) for c in retention.columns]
    return retention.reset_index().rename(columns={"cohort_month": "cohort_month"}).to_dict(orient="records")


@router.get("/recommend/product/{product_id}")
def recommend_similar_products(product_id: int, top_n: int = 5):
    return RecommendationEngine(engine).similar_products(product_id, top_n)


@router.get("/recommend/customer/{customer_id}")
def recommend_for_customer(customer_id: int, top_n: int = 5):
    return RecommendationEngine(engine).recommend_for_customer(customer_id, top_n)
