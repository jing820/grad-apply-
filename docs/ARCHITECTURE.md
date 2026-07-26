# System Architecture

## Layers

```
┌─────────────────────────┐     ┌──────────────────────────┐
│  Streamlit Dashboard     │     │      FastAPI REST API     │
│  (dashboard/)            │     │      (app/)                │
│  - Sales overview        │     │  - /customers  (CRUD)      │
│  - RFM segmentation      │     │  - /products   (CRUD)      │
│  - Cohort retention      │     │  - /orders     (CRUD)      │
│  - Recommendations       │     │  - /analytics  (read)      │
└────────────┬─────────────┘     └────────────┬───────────────┘
             │                                  │
             └──────────────┬───────────────────┘
                             │
                  ┌──────────────────────┐
                  │  Analytics Engine     │
                  │  (analytics/)         │
                  │  - RFM segmentation   │
                  │  - Cohort retention   │
                  │  - Item-based CF      │
                  │    recommendations    │
                  └───────────┬───────────┘
                              │
                  ┌──────────────────────┐
                  │  Data Layer            │
                  │  (app/database.py,     │
                  │   app/models.py)       │
                  │  SQLAlchemy ORM        │
                  │  → SQLite / PostgreSQL │
                  └────────────────────────┘
```

## Why this shape

This project is deliberately structured the way a real information system
is: a normalized transactional database at the bottom, a thin ORM/API
layer for operational CRUD, and a separate analytics layer that reads
from — but never writes to — the transactional schema. That separation
(OLTP vs. OLAP concerns) mirrors how production retail/ERP systems avoid
letting reporting queries lock up transactional tables, and lets the
`analytics/` package be reused by both the REST API and the Streamlit
dashboard without duplicating logic.

- **`app/database.py`** — engine/session setup. Swapping `DATABASE_URL`
  from SQLite to PostgreSQL requires no code changes elsewhere.
- **`app/models.py` / `app/schemas.py`** — ORM models vs. API contracts
  are kept separate on purpose, so the wire format (Pydantic) can evolve
  independently of the storage format (SQLAlchemy).
- **`analytics/data_access.py`** — the single SQL query that flattens the
  normalized schema into an order-line fact table. Every analytics module
  builds on top of this one function instead of writing its own joins.
- **`data/seed_data.py`** — deterministic (seeded) synthetic data
  generator, so the project runs and demos immediately without any real
  or scraped personal data.

## Extending it

- Swap SQLite for PostgreSQL/MySQL by setting `DATABASE_URL`.
- The recommendation engine (`analytics/recommend.py`) recomputes
  similarity from scratch on each call; at production scale this would be
  precomputed on a schedule (e.g. a nightly batch job) and cached.
- Authentication/authorization is out of scope for this demo — a real
  deployment would add it at the FastAPI layer via dependencies.
