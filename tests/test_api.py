from __future__ import annotations


def test_root(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.json()["service"] == "Retail Insights Platform"


def test_create_and_get_customer(client):
    payload = {
        "name": "Chris",
        "email": "chris@example.com",
        "gender": "M",
        "birth_date": "1992-03-04",
        "city": "Seoul",
    }
    create_resp = client.post("/customers", json=payload)
    assert create_resp.status_code == 201
    customer = create_resp.json()
    assert customer["name"] == "Chris"

    get_resp = client.get(f"/customers/{customer['customer_id']}")
    assert get_resp.status_code == 200
    assert get_resp.json()["email"] == "chris@example.com"


def test_get_missing_customer_404(client):
    resp = client.get("/customers/9999")
    assert resp.status_code == 404


def test_create_product_and_order(client):
    product = client.post(
        "/products",
        json={"product_name": "Mug", "category": "Home", "price": 12.5, "cost": 5.0},
    ).json()
    customer = client.post(
        "/customers",
        json={
            "name": "Dana", "email": "dana@example.com", "gender": "F",
            "birth_date": "1998-07-07", "city": "Busan",
        },
    ).json()

    order_resp = client.post(
        "/orders",
        json={
            "customer_id": customer["customer_id"],
            "items": [{"product_id": product["product_id"], "quantity": 2, "unit_price": 12.5}],
        },
    )
    assert order_resp.status_code == 201
    order = order_resp.json()
    assert order["items"][0]["quantity"] == 2

    listed = client.get(f"/orders?customer_id={customer['customer_id']}").json()
    assert len(listed) == 1


def test_create_order_missing_customer_404(client):
    resp = client.post("/orders", json={"customer_id": 12345, "items": [{"product_id": 1, "quantity": 1, "unit_price": 1.0}]})
    assert resp.status_code == 404


def test_create_order_requires_items(client):
    customer = client.post(
        "/customers",
        json={"name": "Eve", "email": "eve@example.com", "gender": "F", "birth_date": "2000-01-01", "city": "Seoul"},
    ).json()
    resp = client.post("/orders", json={"customer_id": customer["customer_id"], "items": []})
    assert resp.status_code == 400
