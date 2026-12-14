# Problem Statement & KPI Definitions

**Project Title:** Sales Performance Dashboard  
**Domain:** Retail & E-Commerce  
**Candidate:** Satyam Kushwaha | **Roll No:** 2500321530175  

---

## 1. Business Problem Statement

Retail and e-commerce leadership teams routinely struggle with fragmented transactional exports containing duplicate order lines, missing geographic or customer attributes, inconsistent date strings, and unverified revenue figures across spreadsheets, databases, and BI dashboards. Without a single conformed source of truth:

- Finance and operations report conflicting top-line revenue totals.
- Deep discounting in specific product sub-categories (such as `Furniture > Tables` and `Furniture > Bookcases`) silently erodes net profit margins while top-line sales look healthy.
- Regional managers lack interactive drill-downs across territory (`Region -> State -> City`) and product hierarchy (`Category -> Sub-Category -> Product Name`) to diagnose underperforming SKUs.

### Solution Objective
Build an end-to-end, industry-grade analytics pipeline that:
1. Cleanses and quarantines dirty retail CSV data using Python (`pandas`), enforcing zero negative/null revenue and deterministic deduplication.
2. Models transactions in a conformed **Kimball Star Schema** implemented in **Oracle SQL 19c+** (DDL, SQL*Loader, `MERGE`, analytical window queries, and reporting views).
3. Reconciles row counts and total sales across **Raw CSV -> Python Pandas -> SQL Layer -> Power BI** within a strict `<= 0.1%` tolerance.
4. Delivers an executive **Power BI Dashboard** (plus an interactive Streamlit/Plotly preview) featuring **6+ KPI cards**, **4 interactive slicers**, **Top 10 products**, **48-month trend with MoM growth**, and **multi-level drill-down**.

---

## 2. Formal KPI Definitions & Governance

| # | KPI Name | Business Formula | Oracle SQL / DAX Logic | Target / Purpose |
| :---: | :--- | :--- | :--- | :--- |
| **1** | **Total Net Sales (USD)** | $\sum \text{Sales}$ across verified order lines | `SUM(FACT_SALES[sales])` | Top-line revenue benchmark (`$2,296,919.49`) |
| **2** | **Total Gross Profit (USD)** | $\sum \text{Profit}$ across verified order lines | `SUM(FACT_SALES[profit])` | Bottom-line commercial profitability (`$286,409.08`) |
| **3** | **Profit Margin %** | $(\text{Total Profit} / \text{Total Sales}) \times 100$ | `DIVIDE([Total Profit], [Total Sales], 0)` | Tracks discount leakage vs healthy pricing (`12.47%`) |
| **4** | **Total Unique Orders** | $\text{COUNT DISTINCT}(\text{Order ID})$ | `DISTINCTCOUNT(FACT_SALES[order_id])` | Measures transaction volume (`5,009` orders) |
| **5** | **Total Units Sold** | $\sum \text{Quantity}$ | `SUM(FACT_SALES[quantity])` | Tracks physical unit throughput (`37,871` units) |
| **6** | **Average Order Value (AOV)** | $\text{Total Sales} / \text{Total Unique Orders}$ | `DIVIDE([Total Sales], [Total Orders], 0)` | Basket size indicator (`$458.56`) |
| **7** | **MoM Sales Growth %** | $(\text{Sales}_t - \text{Sales}_{t-1}) / \text{Sales}_{t-1}$ | `LAG()` in Oracle SQL / `DATEADD(..., -1, MONTH)` in DAX | Monitors monthly momentum & Q4 seasonality |
| **8** | **Top 10 Product Revenue Share %** | $\text{Top 10 Sales} / \text{Total Sales}$ | `DENSE_RANK()` / `TOPN(10, ...)` | Quantifies SKU revenue concentration (`10.65%`) |

---

## 3. Measurable Acceptance Criteria Matrix

| Criterion | Required Threshold | Verified Status |
| :--- | :--- | :---: |
| Top 10 Products Accuracy | Pandas matches SQL & Power BI `DENSE_RANK()` | **PASS (10/10 match)** |
| Monthly Trend Correctness | 48 continuous months summing to Total Sales | **PASS (`$2,296,919.49`)** |
| Total Sales Reconciliation | Source vs SQL vs BI within `0.1%` | **PASS (`0.0122%` variance)** |
| KPI Card Count | At least `5` KPIs | **PASS (`8` DAX KPIs / `6` headline cards)** |
| Interactive Slicers | At least `3` slicers (including Region) | **PASS (`4` slicers: Region, Year/Date, Category, Segment)** |
| Key Data-Quality Edge Cases | Nulls, duplicates, negative amounts, date formats, region slicer | **PASS (`6/6` automated pytest checks)** |
