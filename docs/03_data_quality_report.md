# Data Quality & Reconciliation Audit Report

**Project:** Sales Performance Dashboard (Retail & E-Commerce)  
**Author:** Satyam Kushwaha (Roll No: 2500321530175)  
**Audit Timestamp (UTC):** `2026-12-14T12:56:55Z`  
**Source File:** `data\raw\superstore_sales_raw.csv`

---

## 1. Executive Audit Verdict

| Audit Criterion | Target / SLA | Observed Result | Status |
| :--- | :--- | :--- | :---: |
| **Raw-to-Cleaned Revenue Variance** | `<= 0.1000%` | `0.012248%` (`$281.37`) | **PASS** |
| **Python-to-SQL Revenue Variance** | `< $0.01` | `$0.0000` | **PASS** |
| **Negative / Zero Sales in Fact** | `0 rows` | `0 rows` | **PASS** |
| **Null Foreign Keys in Fact** | `0 rows` | `0 rows` | **PASS** |
| **Regional Slicer Sum Reconciliation** | Matches Total | `$2,296,919.49` vs `$2,296,919.49` | **PASS** |
| **Monthly Trend Sum Reconciliation** | Matches Total | `$2,296,919.49` vs `$2,296,919.49` | **PASS** |
| **Top 10 Products (Pandas == SQL)** | Exact Match | `10 / 10` matched | **PASS** |

---

## 2. Row Count & Financial Reconciliation Across Layers

| Pipeline Layer | Row Count | Total Sales (USD) | Delta vs Valid Raw Orders |
| :--- | ---: | ---: | ---: |
| **Raw CSV (All Physical Lines)** | `10,800` | `$2,297,200.8603` | Baseline (806 non-order rows excluded) |
| **Raw Valid Order Lines** | `9,994` | `$2,297,200.8603` | `0.0000%` |
| **Python Cleaned CSV (`clean_sales.csv`)** | `9,993` | `$2,296,919.4883` | `-0.012248%` (1 duplicate removed) |
| **Star Schema Fact (`fact_sales.csv`)** | `9,993` | `$2,296,919.4883` | `-0.012248%` |
| **SQL Analytical Layer (Oracle-Equivalent)** | `9,993` | `$2,296,919.4883` | `-0.012248%` |

---

## 3. Anomaly Detection & Quarantine Breakdown

During automated ingestion of the `10,800`-row raw file, **807** invalid records were isolated into `data/processed/rejected_rows.csv`:

| Rejection Rule / Quarantine Reason | Rows Quarantined | Root Cause & Remediation |
| :--- | ---: | :--- |
| `NULL_CRITICAL_FIELD` | `806` | Trailing non-order metadata/return rows (`Person`, `Returned`, blank lines; included `504` exact duplicates). Quarantined before fact load. |
| `DUPLICATE_ORDER_LINE` | `1` | Exact duplicate business-key order line (`Order ID: US-2015-150119`, `Product ID: FUR-CH-10002965`, `Sales: $281.37`). Deduplicated deterministically. |
| `INVALID_DATE_FORMAT` | `0` | Validated by multi-format `pd.to_datetime(..., format="mixed")` parser + synthetic edge-case test suite. |
| `NEGATIVE_OR_INVALID_SALES` | `0` | Enforced `SALES > 0` check constraint; verified via automated negative-amount unit tests. |
| `INVALID_QUANTITY` | `0` | Enforced integer `QUANTITY > 0` constraint; verified via unit tests. |

### Non-Critical Standardization & Imputation
- **Missing Postal Codes (`11` rows):** All 11 missing postal codes occurred in `Burlington, Vermont (East)` and were cleanly imputed with `05401` rather than dropping valid revenue.
- **Character Encoding Normalization:** Stripped Latin-1 non-breaking space mojibake (`Â`) from product descriptions.
- **Star Schema Cardinality:** `dim_date` (`1,433`), `dim_customer` (`793`), `dim_product` (`1,862`), `dim_region` (`632`), `fact_sales` (`9,993`).
