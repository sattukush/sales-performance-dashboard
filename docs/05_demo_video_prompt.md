# Demo Video Prompt for Antigravity (60–90 Second Executive Walkthrough)

Use the prompt below in Antigravity / AI video narration or screen-recording workflows to produce a crisp, industry-grade capstone demonstration for **Sales Performance Dashboard** by **Satyam Kushwaha (Roll No: 2500321530175)**.

---

## Antigravity Demo Video Prompt

> **Prompt:**
> Create a 75-second crisp technical & executive product demo video for **"Sales Performance Dashboard"** (Retail & E-Commerce Analytics), built by **Satyam Kushwaha**.
>
> **Visual & Narration Flow:**
> 1. **0:00–0:12 (Hook & Problem):** Show the raw `superstore_sales_raw.csv` (`10,800` rows) containing trailing null metadata rows, exact duplicates, and missing postal codes. Narrate: *"Raw retail exports break executive trust—duplicate lines, missing fields, and mismatched totals across spreadsheets and BI tools."*
> 2. **0:12–0:28 (Python ETL & Automated Testing):** Run `python python/clean_and_model.py` and `pytest -v tests/test_pipeline.py` in the terminal, showing `807` malformed/duplicate rows cleanly quarantined into `rejected_rows.csv`, `9,993` verified lines exported into a 5-table Star Schema, and all `6/6` edge-case tests passing.
> 3. **0:28–0:44 (Oracle SQL Star Schema & Window Functions):** Show `oracle_sql/01_ddl_star_schema.sql` and `03_analytical_queries.sql` (`DENSE_RANK()` Top 10 products, `LAG()` MoM growth, `ROLLUP` regional totals) plus `python/reconcile_and_verify.py` proving `0.0122%` variance (`<= 0.1%` SLA) across Raw CSV, Pandas, and SQL.
> 4. **0:44–1:05 (Interactive Dashboard Demo):** Open the **Sales Performance Dashboard** (`streamlit run dashboard_preview/app.py` / Power BI `.pbip`), highlight the **6 KPI cards** (`$2.30M` Sales, `$286.4K` Profit, `12.47%` Margin, `5,009` Orders, `37,871` Units, `$458.56` AOV), click the **Region slicer** (`West`, `East`, `Central`, `South`), drill down `Technology -> Copiers`, and inspect the **Top 10 Products** and **48-Month Sales Trend**.
> 5. **1:05–1:15 (Business Impact & Closing):** Display the **Insights Summary**: *"West drives 31.6% of sales at 14.9% margin, while capping Furniture discounts recovers profit leakage in Tables and Bookcases. End-to-end reconciled, tested, and production-ready."*

---

## Screen Recording Checklist
- Terminal font size: `14pt+`, dark theme, clean prompt.
- Show `pytest -v` green output (`6 passed`).
- Show Region slicer switching dynamically between `All Regions` and `West` in the dashboard.
- End on the GitHub repository overview & README.
