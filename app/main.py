"""FastAPI entrypoint for the Retail Insights platform.

Run locally:
    uvicorn app.main:app --reload
"""
from __future__ import annotations

from fastapi import FastAPI

from app.database import Base, engine
from app.routers import analytics, customers, orders, products

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Retail Insights Platform",
    description="A management information system for retail operations, "
    "customer analytics, and product recommendations.",
    version="1.0.0",
)

app.include_router(customers.router)
app.include_router(products.router)
app.include_router(orders.router)
app.include_router(analytics.router)


@app.get("/")
def root():
    return {
        "service": "Retail Insights Platform",
        "docs": "/docs",
        "endpoints": ["/customers", "/products", "/orders", "/analytics"],
    }
