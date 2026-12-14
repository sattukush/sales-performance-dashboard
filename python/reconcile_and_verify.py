"""Cross-layer reconciliation & verification script.

Loads the cleaned Star Schema CSVs into a local relational SQL engine (SQLite
executing ANSI/Oracle-equivalent analytical queries), compares Row Counts and
Total Sales across:
  1. Raw Source CSV (valid order lines)
  2. Python Pandas Cleaned Layer (clean_sales.csv & fact_sales.csv)
  3. SQL Star-Schema Layer (FACT_SALES joined with DIM_DATE/DIM_PRODUCT/DIM_REGION)
  4. Executive KPI / Power BI Measure Layer

Outputs `data/processed/reconciliation_report.json` and exits non-zero if
reconciliation variance exceeds 0.1% or any structural check fails.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd


TOLERANCE_PCT = 0.1


def load_star_schema_to_sqlite(processed_dir: Path) -> sqlite3.Connection:
    """Create an in-memory SQLite database mimicking Oracle Star Schema tables."""
    conn = sqlite3.connect(":memory:")
    for table in ("dim_date", "dim_customer", "dim_product", "dim_region", "fact_sales"):
        df = pd.read_csv(processed_dir / f"{table}.csv", dtype={"postal_code": str} if table == "dim_region" else None)
        df.to_sql(table, conn, index=False, if_exists="replace")
    return conn


def run_reconciliation(processed_dir: Path = Path("data/processed")) -> dict[str, Any]:
    """Run full cross-layer reconciliation and analytical verification."""
    dq_summary = json.loads((processed_dir / "dq_audit_summary.json").read_text(encoding="utf-8"))
    clean_df = pd.read_csv(processed_dir / "clean_sales.csv", dtype={"Postal Code": str})
    fact_df = pd.read_csv(processed_dir / "fact_sales.csv")

    conn = load_star_schema_to_sqlite(processed_dir)

    # 1. SQL Core KPIs (mirrors Oracle Query 1 / VW_KPI_EXECUTIVE_SUMMARY)
    sql_kpi_row = pd.read_sql_query(
        """
        SELECT
            COUNT(*) AS fact_row_count,
            COUNT(DISTINCT order_id) AS total_orders,
            SUM(quantity) AS total_units_sold,
            ROUND(SUM(sales), 4) AS total_sales,
            ROUND(SUM(profit), 4) AS total_profit,
            ROUND((SUM(profit) / SUM(sales)) * 100.0, 2) AS profit_margin_pct,
            ROUND(SUM(sales) / COUNT(DISTINCT order_id), 2) AS avg_order_value
        FROM fact_sales
        """,
        conn,
    ).iloc[0].to_dict()

    # 2. SQL Top 10 Products (mirrors Oracle DENSE_RANK() window function query)
    top10_sql = pd.read_sql_query(
        """
        WITH prod_agg AS (
            SELECT
                p.product_id,
                p.product_name,
                p.category,
                p.sub_category,
                COUNT(DISTINCT f.order_id) AS order_count,
                SUM(f.quantity) AS units_sold,
                ROUND(SUM(f.sales), 2) AS total_sales,
                ROUND(SUM(f.profit), 2) AS total_profit,
                ROUND((SUM(f.profit) / SUM(f.sales)) * 100.0, 2) AS margin_pct
            FROM fact_sales f
            JOIN dim_product p ON f.product_key = p.product_key
            GROUP BY p.product_id, p.product_name, p.category, p.sub_category
        )
        SELECT
            product_id,
            product_name,
            category,
            sub_category,
            order_count,
            units_sold,
            total_sales,
            total_profit,
            margin_pct,
            DENSE_RANK() OVER (ORDER BY total_sales DESC) AS rev_rank
        FROM prod_agg
        ORDER BY rev_rank ASC
        LIMIT 10
        """,
        conn,
    )

    # 3. SQL Monthly Trend with MoM Growth (mirrors Oracle LAG() window function query)
    monthly_sql = pd.read_sql_query(
        """
        WITH monthly AS (
            SELECT
                d.year,
                d.month_num,
                d.year_month,
                COUNT(DISTINCT f.order_id) AS orders,
                SUM(f.quantity) AS units_sold,
                ROUND(SUM(f.sales), 2) AS monthly_sales,
                ROUND(SUM(f.profit), 2) AS monthly_profit
            FROM fact_sales f
            JOIN dim_date d ON f.order_date_key = d.date_key
            GROUP BY d.year, d.month_num, d.year_month
        )
        SELECT
            year,
            month_num,
            year_month,
            orders,
            units_sold,
            monthly_sales,
            monthly_profit,
            LAG(monthly_sales, 1) OVER (ORDER BY year, month_num) AS prev_month_sales,
            ROUND(
                ((monthly_sales - LAG(monthly_sales, 1) OVER (ORDER BY year, month_num))
                / NULLIF(LAG(monthly_sales, 1) OVER (ORDER BY year, month_num), 0)) * 100.0,
                2
            ) AS mom_growth_pct
        FROM monthly
        ORDER BY year, month_num
        """,
        conn,
    )

    # 4. SQL Regional Breakdown (verifies Region slicer sums reconcile 100%)
    regional_sql = pd.read_sql_query(
        """
        SELECT
            r.region,
            COUNT(*) AS line_items,
            COUNT(DISTINCT f.order_id) AS orders,
            SUM(f.quantity) AS units_sold,
            ROUND(SUM(f.sales), 2) AS total_sales,
            ROUND(SUM(f.profit), 2) AS total_profit,
            ROUND((SUM(f.profit) / SUM(f.sales)) * 100.0, 2) AS margin_pct,
            ROUND(SUM(f.sales) * 100.0 / SUM(SUM(f.sales)) OVER (), 2) AS revenue_share_pct
        FROM fact_sales f
        JOIN dim_region r ON f.region_key = r.region_key
        GROUP BY r.region
        ORDER BY total_sales DESC
        """,
        conn,
    )

    # 5. SQL Category Breakdown
    category_sql = pd.read_sql_query(
        """
        SELECT
            p.category,
            COUNT(*) AS line_items,
            COUNT(DISTINCT f.order_id) AS orders,
            SUM(f.quantity) AS units_sold,
            ROUND(SUM(f.sales), 2) AS total_sales,
            ROUND(SUM(f.profit), 2) AS total_profit,
            ROUND((SUM(f.profit) / SUM(f.sales)) * 100.0, 2) AS margin_pct,
            ROUND(SUM(f.sales) * 100.0 / SUM(SUM(f.sales)) OVER (), 2) AS revenue_share_pct
        FROM fact_sales f
        JOIN dim_product p ON f.product_key = p.product_key
        GROUP BY p.category
        ORDER BY total_sales DESC
        """,
        conn,
    )

    # 6. SQL Segment Breakdown
    segment_sql = pd.read_sql_query(
        """
        SELECT
            c.segment,
            COUNT(*) AS line_items,
            COUNT(DISTINCT f.order_id) AS orders,
            ROUND(SUM(f.sales), 2) AS total_sales,
            ROUND(SUM(f.profit), 2) AS total_profit,
            ROUND((SUM(f.profit) / SUM(f.sales)) * 100.0, 2) AS margin_pct
        FROM fact_sales f
        JOIN dim_customer c ON f.customer_key = c.customer_key
        GROUP BY c.segment
        ORDER BY total_sales DESC
        """,
        conn,
    )

    conn.close()

    # Cross-verify Pandas vs SQL
    pandas_top10 = (
        clean_df.groupby("Product ID")["Sales"]
        .sum()
        .sort_values(ascending=False)
        .head(10)
        .round(2)
        .tolist()
    )
    sql_top10_vals = top10_sql["total_sales"].tolist()

    raw_sales = float(dq_summary["raw_valid_order_rows_sales_sum"])
    pandas_sales = float(clean_df["Sales"].sum())
    fact_sales = float(fact_df["sales"].sum())
    sql_sales = float(sql_kpi_row["total_sales"])
    regional_sum_sales = float(regional_sql["total_sales"].sum())
    monthly_sum_sales = float(monthly_sql["monthly_sales"].sum())

    raw_vs_sql_pct = abs(sql_sales - raw_sales) / raw_sales * 100.0 if raw_sales else 0.0
    pandas_vs_sql_diff = abs(pandas_sales - sql_sales)

    checks = {
        "row_count_clean_vs_fact_match": len(clean_df) == len(fact_df) == int(sql_kpi_row["fact_row_count"]),
        "raw_vs_sql_within_0_1_pct": raw_vs_sql_pct <= TOLERANCE_PCT,
        "pandas_vs_sql_exact_match": pandas_vs_sql_diff < 0.01,
        "regional_sum_matches_total": abs(regional_sum_sales - sql_sales) < 1.0,
        "monthly_sum_matches_total": abs(monthly_sum_sales - sql_sales) < 1.0,
        "top10_pandas_matches_sql": pandas_top10 == sql_top10_vals,
        "no_negative_sales_in_fact": bool((fact_df["sales"] > 0).all()),
        "no_null_keys_in_fact": bool(
            fact_df[["order_date_key", "customer_key", "product_key", "region_key"]]
            .notnull()
            .all()
            .all()
        ),
    }

    report = {
        "reconciliation_status": "PASS" if all(checks.values()) else "FAIL",
        "tolerance_threshold_pct": TOLERANCE_PCT,
        "layers": {
            "raw_valid_orders": {
                "row_count": int(dq_summary["raw_row_count"] - dq_summary["rejected_null_critical_rows"]),
                "total_sales": round(raw_sales, 4),
            },
            "python_cleaned_csv": {
                "row_count": len(clean_df),
                "total_sales": round(pandas_sales, 4),
            },
            "star_schema_fact_csv": {
                "row_count": len(fact_df),
                "total_sales": round(fact_sales, 4),
            },
            "sql_analytical_layer": {
                "row_count": int(sql_kpi_row["fact_row_count"]),
                "total_sales": round(sql_sales, 4),
            },
        },
        "variance": {
            "raw_vs_sql_abs": round(abs(sql_sales - raw_sales), 4),
            "raw_vs_sql_pct": round(raw_vs_sql_pct, 6),
            "pandas_vs_sql_abs": round(pandas_vs_sql_diff, 4),
        },
        "kpis": sql_kpi_row,
        "checks": checks,
        "top10_products": top10_sql.to_dict(orient="records"),
        "monthly_trend": monthly_sql.to_dict(orient="records"),
        "regional_breakdown": regional_sql.to_dict(orient="records"),
        "category_breakdown": category_sql.to_dict(orient="records"),
        "segment_breakdown": segment_sql.to_dict(orient="records"),
    }

    (processed_dir / "reconciliation_report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    return report


def main() -> None:
    report = run_reconciliation()
    print("Reconciliation Status:", report["reconciliation_status"])
    print("Variance (Raw vs SQL):", f"{report['variance']['raw_vs_sql_pct']:.6f}%")
    print("Checks:", json.dumps(report["checks"], indent=2))
    if report["reconciliation_status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
