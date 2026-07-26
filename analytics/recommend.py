"""Item-based collaborative filtering recommendation engine.

Builds a customer x product purchase matrix, computes cosine
similarity between product columns, and recommends products that
are frequently co-purchased with a customer's own purchase history.
This is the same core technique behind "customers who bought this
also bought" features in e-commerce systems.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sqlalchemy.engine import Engine

from analytics.data_access import load_order_lines


def _purchase_matrix(df: pd.DataFrame) -> pd.DataFrame:
    matrix = (
        df.groupby(["customer_id", "product_id"])["quantity"]
        .sum()
        .unstack(fill_value=0)
    )
    return matrix


def _cosine_similarity(matrix: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(matrix, axis=0, keepdims=True)
    norms[norms == 0] = 1e-9
    normalized = matrix / norms
    return normalized.T @ normalized


class RecommendationEngine:
    def __init__(self, engine: Engine):
        df = load_order_lines(engine)
        self.product_names = df.drop_duplicates("product_id").set_index("product_id")["product_name"]
        self.matrix = _purchase_matrix(df)
        if not self.matrix.empty:
            sim = _cosine_similarity(self.matrix.to_numpy(dtype=float))
            self.similarity = pd.DataFrame(sim, index=self.matrix.columns, columns=self.matrix.columns)
        else:
            self.similarity = pd.DataFrame()

    def similar_products(self, product_id: int, top_n: int = 5) -> list[dict]:
        if self.similarity.empty or product_id not in self.similarity.columns:
            return []
        scores = self.similarity[product_id].drop(index=product_id).sort_values(ascending=False).head(top_n)
        return [
            {"product_id": int(pid), "product_name": self.product_names.get(pid, "unknown"), "score": round(float(s), 4)}
            for pid, s in scores.items()
            if s > 0
        ]

    def recommend_for_customer(self, customer_id: int, top_n: int = 5) -> list[dict]:
        if self.matrix.empty or customer_id not in self.matrix.index:
            return []
        purchased = self.matrix.loc[customer_id]
        bought_ids = purchased[purchased > 0].index
        if len(bought_ids) == 0 or self.similarity.empty:
            return []

        scores = self.similarity[bought_ids].sum(axis=1)
        scores = scores.drop(index=[pid for pid in bought_ids if pid in scores.index])
        scores = scores.sort_values(ascending=False).head(top_n)
        return [
            {"product_id": int(pid), "product_name": self.product_names.get(pid, "unknown"), "score": round(float(s), 4)}
            for pid, s in scores.items()
            if s > 0
        ]
