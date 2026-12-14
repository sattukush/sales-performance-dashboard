# Sales Performance Dashboard (Retail & E-Commerce)

**Candidate:** Satyam Kushwaha | **Roll No:** `2500321530175` | **Program:** HCLTech Career Shaper (2nd-Year B.Tech)  
**Stack:** Python (`pandas`, `pytest`, `matplotlib`, `streamlit`, `plotly`) • Oracle SQL 19c+ • Microsoft Power BI (`.pbip` / DAX / Power Query M)

---

## Executive Overview

An end-to-end, reconciled **Retail & E-Commerce Sales Performance Analytics Pipeline** that transforms dirty transactional CSV data (`10,800` raw records) into a conformed **Kimball Star Schema** (`9,993` verified order lines), executes **Oracle SQL** analytical window queries and reporting views, verifies financial reconciliation within **`0.0122%`** (`<= 0.1%` SLA), and delivers an interactive **Power BI Dashboard** (plus a live **Streamlit/Plotly preview**).

### Reconciled Headline KPIs
| KPI | Value |
| :--- | ---: |
| **Total Net Sales** | **`$2,296,919.49`** |
| **Total Gross Profit** | **`$286,409.08`** |
| **Profit Margin %** | **`12.47%`** |
| **Total Unique Orders** | **`5,009`** (`9,993` order lines) |
| **Total Units Sold** | **`37,871`** |
| **Average Order Value (AOV)** | **`$458.56`** |

---

## Architecture & Repository Structure

```text
├── data/
│   ├── raw/
│   │   └── superstore_sales_raw.csv        # Source Kaggle-style Superstore CSV (10,800 rows)
│   └── processed/                          # Clean flat CSV, Quarantine log, & 5 Star Schema CSVs
├── docs/
│   ├── 01_problem_statement_and_kpis.md    # Business problem, 8 KPI definitions & acceptance matrix
│   ├── 02_star_schema_architecture.md      # Mermaid ER & pipeline architecture diagrams
│   ├── 03_data_quality_report.md           # Automated data-quality & reconciliation audit report
│   ├── 04_insights_summary.md              # Executive insights, Top 10 SKUs, & margin leakage findings
│   └── 05_demo_video_prompt.md             # 75-second Antigravity demo video prompt & storyboard
├── oracle_sql/
│   ├── 01_ddl_star_schema.sql              # Oracle DDL: Staging, Quarantine, 4 Dims, Fact, Constraints, Indexes
│   ├── 02_load_data.ctl                    # SQL*Loader bulk ingestion control file
│   ├── 02_load_and_merge.sql               # Quarantine INSERT + Dimension/Fact MERGE pipeline
│   ├── 03_analytical_queries.sql           # Joins, GROUP BY, ROLLUP, DENSE_RANK(), LAG(), NTILE(4)
│   ├── 04_views_for_powerbi.sql            # 5 BI-ready Oracle views
│   └── 05_reconciliation_checks.sql        # Cross-layer Oracle reconciliation & DQ audit queries
├── powerbi/
│   ├── SalesPerformanceDashboard.pbip      # Power BI Project + TMDL Semantic Model & Report
│   ├── dax_measures.dax                    # Complete DAX measure library (KPIs, MoM, YoY, Rank)
│   ├── power_query_m.m                     # Power Query M connector (CSV & Oracle DB modes)
│   └── POWERBI_BUILD_GUIDE.md              # Step-by-step .pbix save & visual layout guide
├── python/
│   ├── clean_and_model.py                  # Pandas ETL, quarantine engine, & Star Schema builder
│   ├── reconcile_and_verify.py             # Cross-layer verification (Raw CSV vs Pandas vs SQL)
│   ├── generate_reports.py                 # Generates DQ & Insights markdown reports from data
│   ├── generate_submission_pdfs.py         # Generates academic submission PDFs with embedded charts
│   └── notebooks/01_eda_and_cleaning.ipynb # Interactive EDA & ETL notebook
├── dashboard_preview/
│   └── app.py                              # Interactive Streamlit + Plotly dashboard (6 KPIs, 4 slicers, drill-down)
├── reports/
│   ├── Dataset_Proof_and_Metadata_Report_Satyam_Kushwaha.pdf
│   └── Sales_Performance_Dashboard_Report_Satyam_Kushwaha.pdf
└── tests/
    └── test_pipeline.py                    # Pytest suite (nulls, dupes, negative sales, date errors, region slicer, 0.1% SLA)
```

---

## Quickstart & Verification

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run Python ETL & Star Schema builder
python python/clean_and_model.py

# 3. Run cross-layer SQL reconciliation (Raw CSV vs Pandas vs SQL)
python python/reconcile_and_verify.py

# 4. Run automated test suite (6 key edge-case & reconciliation tests)
python -m pytest -v tests/test_pipeline.py

# 5. Launch interactive Dashboard Preview
streamlit run dashboard_preview/app.py
```

---

## Acceptance Criteria Checklist

- [x] **Top 10 Products & 48-Month Trend Verified:** 10/10 match between Python `pandas` and SQL `DENSE_RANK()` / `LAG()` window queries.
- [x] **Total Sales Reconciliation `<= 0.1%`:** `0.012248%` variance between valid raw order lines (`$2,297,200.86`) and cleaned Star Schema (`$2,296,919.49`, 1 exact duplicate line removed); `$0.0000` difference between Python, Star Schema CSV, and SQL layer.
- [x] **At Least 5 KPIs & 3 Slicers:** Delivered **6 KPI cards** (plus 8+ DAX measures) and **4 interactive slicers** (`Region`, `Order Year`, `Category`, `Segment`) with `Category -> Sub-Category -> Product` and `Region -> State -> City` drill-downs.
- [x] **Edge-Case Test Coverage:** Verified handling of null rows (`806` quarantined), duplicate lines (`1` quarantined), negative amounts, invalid date formats, and Region slicer totals.
