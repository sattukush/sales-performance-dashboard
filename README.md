# Retail Sales Performance Dashboard

**Dataset:** user-provided `retail_customer_sales_dataset.csv`  
**Stack:** Python, Pandas, Streamlit, Plotly, pytest

## Overview
Interactive analysis of sales, profit, products, customer segments, regional performance, satisfaction and returns.

## Dataset snapshot
- 7,084 raw rows × 24 columns.
- 61 exact duplicate rows removed; 7,023 cleaned rows.
- 7,000 distinct transaction IDs, 1,576 customers, 25 products, 5 categories.
- Order dates: 2023-01-01 to 2024-12-31.
- Processed totals: Sales 76,959,144.11; Cost 51,764,802.96; Profit 25,194,341.15; Quantity 21,141.

**Dataset file note:** the CSV itself is not included in this repository update. Place the supplied file at `data/raw/retail_customer_sales_dataset.csv` before running the ETL or dashboard. The source amounts' currency convention should be confirmed before external financial reporting.

## Run locally
```bash
pip install -r requirements.txt
python python/clean_and_model.py
streamlit run dashboard_preview/app.py
python -m pytest -v
```

## Dashboard features
Six KPI cards; filters for region, category, customer segment and order month; monthly trend; regional/category/state analysis; top products; customer segment and satisfaction analysis; data-quality audit.

## Data quality
Exact duplicates are removed; region and gender variants are standardized; dates and numeric columns are parsed. Missing/out-of-range age, discount and delivery-date values are retained with flags. `Transaction_ID` is not a unique row key.

## Scope
This repository contains Python ETL and a Streamlit/Plotly dashboard. Old Superstore-specific Oracle SQL and Power BI assets have been removed because they did not match the supplied dataset schema. No Oracle or Power BI integration is claimed.
