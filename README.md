# Retail Sales Performance Dashboard

**Dataset:** `retail_customer_sales_dataset.csv` (user-provided source)  
**Stack:** Python, Pandas, Streamlit, Plotly, pytest

## Overview
Interactive analysis of sales, profit, products, customer segments, regional performance, satisfaction and returns.

## Dataset snapshot
- 7,084 raw rows × 24 columns.
- 61 exact duplicate rows removed; 7,023 cleaned rows.
- 7,000 distinct transaction IDs, 1,576 customers, 25 products, 5 categories.
- Order dates: 2023-01-01 to 2024-12-31.
- Processed totals: Sales 76,959,144.11; Cost 51,764,802.96; Profit 25,194,341.15; Quantity 21,141.

Amounts are displayed with ₹ in the dashboard; confirm the source currency convention before external financial reporting.

## Structure
```
data/raw/retail_customer_sales_dataset.csv
data/processed/cleaned_sales.csv
data/processed/quality_audit.json
python/clean_and_model.py
dashboard_preview/app.py
docs/
reports/
tests/test_pipeline.py
```

## Run locally
```bash
pip install -r requirements.txt
python python/clean_and_model.py
streamlit run dashboard_preview/app.py
python -m pytest -v
```

## Features
- Six KPIs: sales, profit, margin, transactions, customers, units sold.
- Filters: region, category, customer segment, order month.
- Monthly trend, regional share, category/state analysis, top products and segment performance.
- Data-quality audit with record-level flags.

## Data quality
Exact duplicates are removed; region/gender variants are standardized; dates and numeric columns are parsed. Missing/out-of-range age, discount and delivery-date values are retained with flags. `Transaction_ID` is not a unique row key.

## Scope
This version contains the Python ETL and Streamlit/Plotly dashboard. Old Superstore-specific Oracle SQL and Power BI assets are not part of this dataset-aligned version.
