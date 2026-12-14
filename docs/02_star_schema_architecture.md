# Star Schema & Entity-Relationship Architecture

**Project:** Sales Performance Dashboard (Retail & E-Commerce)  
**Grain of `FACT_SALES`:** One verified retail order line item (`Order ID` + `Product ID` + `Sales` + `Quantity` + `Discount`).

---

## 1. Star Schema ER Diagram

```mermaid
erDiagram
    FACT_SALES {
        NUMBER sales_fact_id PK
        NUMBER row_id
        VARCHAR2 order_id
        NUMBER order_date_key FK
        NUMBER ship_date_key FK
        NUMBER customer_key FK
        NUMBER product_key FK
        NUMBER region_key FK
        VARCHAR2 ship_mode
        NUMBER sales
        NUMBER quantity
        NUMBER discount
        NUMBER profit
        NUMBER profit_margin_pct
        NUMBER ship_days
    }

    DIM_DATE {
        NUMBER date_key PK
        DATE full_date
        NUMBER year
        NUMBER quarter
        VARCHAR2 quarter_label
        NUMBER month_num
        VARCHAR2 month_name
        VARCHAR2 year_month
        NUMBER day_of_month
        VARCHAR2 day_of_week
        NUMBER is_weekend
    }

    DIM_CUSTOMER {
        NUMBER customer_key PK
        VARCHAR2 customer_id
        VARCHAR2 customer_name
        VARCHAR2 segment
    }

    DIM_PRODUCT {
        NUMBER product_key PK
        VARCHAR2 product_id
        VARCHAR2 product_name
        VARCHAR2 category
        VARCHAR2 sub_category
    }

    DIM_REGION {
        NUMBER region_key PK
        VARCHAR2 country
        VARCHAR2 region
        VARCHAR2 state
        VARCHAR2 city
        VARCHAR2 postal_code
    }

    DIM_DATE ||--o{ FACT_SALES : "order_date_key (active)"
    DIM_DATE ||--o{ FACT_SALES : "ship_date_key (role-playing)"
    DIM_CUSTOMER ||--o{ FACT_SALES : "customer_key"
    DIM_PRODUCT ||--o{ FACT_SALES : "product_key"
    DIM_REGION ||--o{ FACT_SALES : "region_key"
```

---

## 2. End-to-End Data Pipeline Flow

```mermaid
flowchart LR
    A["Raw Kaggle CSV<br/>(10,800 rows)"] --> B["Python Pandas ETL<br/>(clean_and_model.py)"]
    B -->|807 bad rows| C["Quarantine Log<br/>(rejected_rows.csv / ERR_SALES_QUARANTINE)"]
    B -->|9,993 verified rows| D["Star Schema CSVs<br/>(dim_* & fact_sales)"]
    D --> E["Oracle SQL 19c+<br/>(DDL, MERGE, Views, Window Queries)"]
    D --> F["Power BI (.pbip / .pbix)<br/>& Streamlit Preview"]
    E --> G["Reconciliation Engine<br/>(<= 0.1% Variance Check)"]
    F --> G
```

---

## 3. Dimension & Fact Design Notes

| Table | Row Count | Primary Key | Natural Key | Hierarchies / Slicer Support |
| :--- | ---: | :--- | :--- | :--- |
| `FACT_SALES` | `9,993` | `sales_fact_id` | `(order_id, product_key, sales, quantity, discount)` | Numeric measures (`sales`, `profit`, `quantity`, `discount`) |
| `DIM_DATE` | `1,433` | `date_key` (`YYYYMMDD`) | `full_date` | `Year -> Quarter -> Month -> Date` |
| `DIM_CUSTOMER` | `793` | `customer_key` | `customer_id` | `Segment -> Customer Name` |
| `DIM_PRODUCT` | `1,862` | `product_key` | `product_id` | `Category -> Sub-Category -> Product Name` |
| `DIM_REGION` | `632` | `region_key` | `(country, region, state, city, postal_code)` | `Region -> State -> City -> Postal Code` |
