"""Shared pytest fixtures: an isolated in-memory SQLite database so
tests never touch the real data/shop.db file."""
from __future__ import annotations

import datetime as dt

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models
from app.database import Base, get_db
from app.main import app


@pytest.fixture()
def test_engine():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def db_session(test_engine):
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(test_engine, db_session):
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    from fastapi.testclient import TestClient

    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def sample_data(db_session):
    """Two customers, two products, and a handful of orders so
    analytics functions have something to compute against."""
    c1 = models.Customer(
        name="Alice", email="alice@example.com", gender="F",
        birth_date=dt.date(1995, 1, 1), city="Seoul",
        signup_date=dt.date.today() - dt.timedelta(days=200),
    )
    c2 = models.Customer(
        name="Bob", email="bob@example.com", gender="M",
        birth_date=dt.date(1990, 5, 5), city="Busan",
        signup_date=dt.date.today() - dt.timedelta(days=100),
    )
    p1 = models.Product(product_name="Widget", category="Gadgets", price=10.0, cost=4.0)
    p2 = models.Product(product_name="Gizmo", category="Gadgets", price=20.0, cost=8.0)
    db_session.add_all([c1, c2, p1, p2])
    db_session.flush()

    for days_ago, customer, product, qty in [
        (5, c1, p1, 2), (30, c1, p2, 1), (60, c1, p1, 1),
        (10, c2, p2, 3),
    ]:
        order = models.Order(
            customer_id=customer.customer_id,
            order_date=dt.datetime.now() - dt.timedelta(days=days_ago),
            status="completed",
        )
        db_session.add(order)
        db_session.flush()
        db_session.add(models.OrderItem(
            order_id=order.order_id, product_id=product.product_id,
            quantity=qty, unit_price=product.price,
        ))
    db_session.commit()
    return {"customers": [c1, c2], "products": [p1, p2]}
