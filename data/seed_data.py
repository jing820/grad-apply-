"""Generate a realistic synthetic retail dataset for the Retail Insights
platform, so the analytics and recommendation modules have data to work
with without requiring any real customer information.

Usage:
    python -m data.seed_data [--customers 300] [--months 18] [--reset]
"""
from __future__ import annotations

import argparse
import datetime as dt
import random

from faker import Faker

from app.database import Base, SessionLocal, engine
from app.models import Customer, Order, OrderItem, Product

fake = Faker()
Faker.seed(42)
random.seed(42)

CATEGORIES = {
    "Electronics": [("Wireless Earbuds", 59), ("Bluetooth Speaker", 45), ("Smartwatch", 129),
                    ("Laptop Stand", 32), ("USB-C Hub", 28), ("Mechanical Keyboard", 89)],
    "Home & Living": [("Ceramic Mug Set", 22), ("LED Desk Lamp", 35), ("Throw Blanket", 40),
                       ("Aroma Diffuser", 30), ("Storage Basket", 18)],
    "Fashion": [("Canvas Tote Bag", 25), ("Wool Scarf", 33), ("Sneakers", 75),
                ("Denim Jacket", 68), ("Leather Wallet", 42)],
    "Books & Stationery": [("Notebook Set", 12), ("Fountain Pen", 24), ("Desk Planner", 20),
                            ("Sticky Notes Pack", 8)],
    "Beauty": [("Facial Serum", 38), ("Lip Balm Trio", 15), ("Sunscreen SPF50", 21),
               ("Hair Dryer", 55)],
    "Sports": [("Yoga Mat", 29), ("Resistance Bands", 19), ("Water Bottle", 16),
               ("Running Shorts", 27)],
}
CITIES = ["Seoul", "Busan", "Incheon", "Daegu", "Daejeon", "Gwangju", "Taipei", "Taichung"]


def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def seed(num_customers: int, months: int):
    session = SessionLocal()
    try:
        if session.query(Customer).first():
            print("Database already contains data. Use --reset to regenerate.")
            return

        today = dt.date.today()
        earliest_signup = today - dt.timedelta(days=30 * months)

        customers = []
        for _ in range(num_customers):
            signup_date = fake.date_between(start_date=earliest_signup, end_date=today)
            customer = Customer(
                name=fake.name(),
                email=fake.unique.email(),
                gender=random.choice(["M", "F"]),
                birth_date=fake.date_of_birth(minimum_age=18, maximum_age=65),
                city=random.choice(CITIES),
                signup_date=signup_date,
            )
            customers.append(customer)
        session.add_all(customers)
        session.flush()

        products = []
        for category, items in CATEGORIES.items():
            for name, base_price in items:
                cost = round(base_price * random.uniform(0.4, 0.65), 2)
                products.append(
                    Product(product_name=name, category=category, price=base_price, cost=cost)
                )
        session.add_all(products)
        session.flush()

        # Power-law-ish popularity: a handful of "hit" products get bought far more often.
        weights = [random.paretovariate(1.5) for _ in products]

        order_count = 0
        for customer in customers:
            # Repeat customers place multiple orders; loyalty skews with tenure.
            tenure_days = max((today - customer.signup_date).days, 1)
            expected_orders = max(1, int(tenure_days / random.randint(25, 90)))
            num_orders = min(expected_orders, 15)

            for _ in range(num_orders):
                order_date = fake.date_time_between(
                    start_date=dt.datetime.combine(customer.signup_date, dt.time()),
                    end_date=dt.datetime.combine(today, dt.time()),
                )
                status = random.choices(
                    ["completed", "returned", "cancelled"], weights=[0.88, 0.07, 0.05]
                )[0]
                order = Order(customer_id=customer.customer_id, order_date=order_date, status=status)
                session.add(order)
                session.flush()

                num_items = random.randint(1, 4)
                chosen = random.choices(products, weights=weights, k=num_items)
                for product in set(chosen):
                    session.add(
                        OrderItem(
                            order_id=order.order_id,
                            product_id=product.product_id,
                            quantity=random.randint(1, 3),
                            unit_price=product.price,
                        )
                    )
                order_count += 1

        session.commit()
        print(f"Seeded {len(customers)} customers, {len(products)} products, {order_count} orders.")
    finally:
        session.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed the Retail Insights database.")
    parser.add_argument("--customers", type=int, default=300)
    parser.add_argument("--months", type=int, default=18)
    parser.add_argument("--reset", action="store_true", help="Drop and recreate all tables first")
    args = parser.parse_args()

    if args.reset:
        reset_db()
    else:
        Base.metadata.create_all(bind=engine)

    seed(args.customers, args.months)
