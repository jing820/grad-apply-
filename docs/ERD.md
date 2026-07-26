# Entity-Relationship Diagram

The schema is normalized to third normal form (3NF): customer and product
attributes are stored once, and the `orders` / `order_items` split lets a
single order contain multiple line items without repeating group data.

```mermaid
erDiagram
    CUSTOMER ||--o{ ORDER : places
    ORDER ||--|{ ORDER_ITEM : contains
    PRODUCT ||--o{ ORDER_ITEM : "sold as"

    CUSTOMER {
        int customer_id PK
        string name
        string email
        string gender
        date birth_date
        string city
        date signup_date
    }
    PRODUCT {
        int product_id PK
        string product_name
        string category
        float price
        float cost
    }
    ORDER {
        int order_id PK
        int customer_id FK
        datetime order_date
        string status
    }
    ORDER_ITEM {
        int order_item_id PK
        int order_id FK
        int product_id FK
        int quantity
        float unit_price
    }
```

## Design notes

- **`unit_price` is captured on `order_items`, not looked up from `products`
  at read time** — prices change over time, and an order must always
  reflect what the customer actually paid.
- **`status`** on `orders` (`completed` / `cancelled` / `returned`) lets
  analytics exclude non-revenue-generating orders without deleting rows,
  preserving an audit trail.
- Indexes: primary keys are indexed by default; `customer_id` and
  `product_id` on `order_items`/`orders` are foreign keys and are the join
  columns used by every analytics query in `analytics/data_access.py`.
