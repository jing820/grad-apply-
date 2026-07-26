from __future__ import annotations

import pytest

from analytics.cohort import compute_cohort_retention
from analytics.recommend import RecommendationEngine
from analytics.rfm import compute_rfm, segment_summary


def test_rfm_computes_expected_customers(test_engine, sample_data):
    rfm = compute_rfm(test_engine)
    assert set(rfm["customer_id"]) == {c.customer_id for c in sample_data["customers"]}
    assert {"recency_days", "frequency", "monetary", "segment"}.issubset(rfm.columns)

    alice_id = sample_data["customers"][0].customer_id
    alice_row = rfm[rfm["customer_id"] == alice_id].iloc[0]
    # Alice has 3 completed orders totalling 2*10 + 20 + 10 = 50
    assert alice_row["frequency"] == 3
    assert alice_row["monetary"] == 50.0


def test_rfm_segment_summary_covers_all_customers(test_engine, sample_data):
    rfm = compute_rfm(test_engine)
    summary = segment_summary(rfm)
    assert summary["customers"].sum() == len(sample_data["customers"])


def test_rfm_empty_db_returns_empty_frame(test_engine):
    rfm = compute_rfm(test_engine)
    assert rfm.empty


def test_cohort_retention_shape(test_engine, sample_data):
    retention = compute_cohort_retention(test_engine)
    assert not retention.empty
    # every retention value is a fraction of a cohort's ever-active customers
    assert ((retention.dropna(how="all").fillna(0) >= 0) & (retention.fillna(0) <= 1.0)).all().all()


def test_recommendation_engine_similar_products(test_engine, sample_data):
    p1, p2 = sample_data["products"]
    engine_reco = RecommendationEngine(test_engine)
    similar = engine_reco.similar_products(p1.product_id)
    # Alice bought both, Bob bought only p2, so the two are partially but
    # not perfectly correlated: cosine((3,0), (1,3)) = 3 / (3 * sqrt(10))
    assert similar and similar[0]["product_id"] == p2.product_id
    assert similar[0]["score"] == pytest.approx(0.3162, abs=1e-3)


def test_recommendation_engine_for_customer(test_engine, sample_data):
    c1, _ = sample_data["customers"]
    engine_reco = RecommendationEngine(test_engine)
    recs = engine_reco.recommend_for_customer(c1.customer_id)
    assert isinstance(recs, list)


def test_recommendation_engine_unknown_ids_return_empty(test_engine, sample_data):
    engine_reco = RecommendationEngine(test_engine)
    assert engine_reco.similar_products(999999) == []
    assert engine_reco.recommend_for_customer(999999) == []
