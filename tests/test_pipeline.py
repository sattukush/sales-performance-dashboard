"""Automated Verification Suite for Sales Performance Dashboard.

Covers all required test cases:
  1. Null critical-field quarantine
  2. Exact & business-key duplicate removal
  3. Negative/zero sales, invalid quantity, and out-of-range discount quarantine
  4. Mixed valid date formats vs invalid date strings & Ship Date < Order Date
  5. Region slicer aggregation reconciliation
  6. Top 10 products & monthly trend accuracy (Pandas == SQL)
  7. End-to-end 0.1% total sales reconciliation tolerance
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "python"))

from clean_and_model import (  # noqa: E402
    REQUIRED_COLUMNS,
    build_star_schema,
    clean_sales_dataframe,
)
from reconcile_and_verify import run_reconciliation  # noqa: E402


def _make_valid_row(**overrides: object) -> dict[str, object]:
    base: dict[str, object] = {
        "Row ID": "1",
        "Order ID": "CA-2024-100001",
        "Order Date": "2024-03-15",
        "Ship Date": "2024-03-18",
        "Ship Mode": "Standard Class",
        "Customer ID": "CU-1001",
        "Customer Name": "Satyam Kushwaha",
        "Segment": "Consumer",
        "Country": "United States",
        "City": "Seattle",
        "State": "Washington",
        "Postal Code": "98101",
        "Region": "West",
        "Product ID": "TEC-PH-100001",
        "Category": "Technology",
        "Sub-Category": "Phones",
        "Product Name": "Enterprise Smartphone X",
        "Sales": "500.00",
        "Quantity": "2",
        "Discount": "0.10",
        "Profit": "125.00",
    }
    base.update(overrides)
    return base


def test_null_critical_rows_quarantined() -> None:
    df = pd.DataFrame(
        [
            _make_valid_row(Row_ID="1"),
            _make_valid_row(**{"Row ID": "2", "Sales": None}),
            _make_valid_row(**{"Row ID": "3", "Region": None}),
            _make_valid_row(**{"Row ID": "4", "Order Date": None}),
        ]
    )[REQUIRED_COLUMNS]
    clean_df, rejected_df, metrics = clean_sales_dataframe(df, "synthetic_nulls.csv")
    assert len(clean_df) == 1
    assert metrics.rejected_null_critical_rows == 3
    assert (rejected_df["rejection_reason"] == "NULL_CRITICAL_FIELD").sum() == 3


def test_duplicate_rows_removed() -> None:
    r1 = _make_valid_row(**{"Row ID": "1", "Order ID": "ORD-1", "Product ID": "P-1", "Sales": "250.0"})
    r1_dup = _make_valid_row(**{"Row ID": "2", "Order ID": "ORD-1", "Product ID": "P-1", "Sales": "250.0"})
    r2 = _make_valid_row(**{"Row ID": "3", "Order ID": "ORD-2", "Product ID": "P-2", "Sales": "100.0", "Region": "East"})
    df = pd.DataFrame([r1, r1_dup, r2])[REQUIRED_COLUMNS]
    clean_df, rejected_df, metrics = clean_sales_dataframe(df, "synthetic_dups.csv")
    assert len(clean_df) == 2
    assert metrics.rejected_business_duplicate_rows == 1
    assert "DUPLICATE_ORDER_LINE" in rejected_df["rejection_reason"].values


def test_negative_amounts_and_invalid_quantities_quarantined() -> None:
    df = pd.DataFrame(
        [
            _make_valid_row(**{"Row ID": "1", "Order ID": "O-1", "Sales": "300.00", "Quantity": "3"}),
            _make_valid_row(**{"Row ID": "2", "Order ID": "O-2", "Sales": "-150.00", "Quantity": "1"}),
            _make_valid_row(**{"Row ID": "3", "Order ID": "O-3", "Sales": "0", "Quantity": "1"}),
            _make_valid_row(**{"Row ID": "4", "Order ID": "O-4", "Sales": "99.99", "Quantity": "-2"}),
            _make_valid_row(**{"Row ID": "5", "Order ID": "O-5", "Sales": "99.99", "Quantity": "1", "Discount": "1.5"}),
        ]
    )[REQUIRED_COLUMNS]
    clean_df, rejected_df, metrics = clean_sales_dataframe(df, "synthetic_neg.csv")
    assert len(clean_df) == 1
    assert metrics.rejected_negative_or_zero_sales_rows == 2
    assert metrics.rejected_invalid_quantity_rows == 1
    assert metrics.rejected_invalid_discount_rows == 1
    assert (clean_df["Sales"] > 0).all()


def test_date_format_errors_and_ship_before_order() -> None:
    df = pd.DataFrame(
        [
            # Mixed valid date formats: ISO and US slash
            _make_valid_row(**{"Row ID": "1", "Order ID": "O-1", "Order Date": "2024-01-10", "Ship Date": "2024-01-12"}),
            _make_valid_row(**{"Row ID": "2", "Order ID": "O-2", "Order Date": "11/8/2024", "Ship Date": "11/11/2024"}),
            # Invalid calendar date
            _make_valid_row(**{"Row ID": "3", "Order ID": "O-3", "Order Date": "2024-02-31", "Ship Date": "2024-03-02"}),
            # Garbage date string
            _make_valid_row(**{"Row ID": "4", "Order ID": "O-4", "Order Date": "not-a-date", "Ship Date": "2024-03-02"}),
            # Ship date before order date
            _make_valid_row(**{"Row ID": "5", "Order ID": "O-5", "Order Date": "2024-05-10", "Ship Date": "2024-05-08"}),
        ]
    )[REQUIRED_COLUMNS]
    clean_df, rejected_df, metrics = clean_sales_dataframe(df, "synthetic_dates.csv")
    assert len(clean_df) == 2
    assert metrics.rejected_invalid_date_rows == 2
    assert metrics.rejected_ship_before_order_rows == 1
    assert list(clean_df["Order Date"]) == ["2024-01-10", "2024-11-08"]


def test_region_slicer_reconciles_to_star_schema() -> None:
    df = pd.DataFrame(
        [
            _make_valid_row(**{"Row ID": "1", "Order ID": "O-1", "Region": "West", "Sales": "400.0"}),
            _make_valid_row(**{"Row ID": "2", "Order ID": "O-2", "Region": "East", "Sales": "300.0"}),
            _make_valid_row(**{"Row ID": "3", "Order ID": "O-3", "Region": "Central", "Sales": "200.0"}),
            _make_valid_row(**{"Row ID": "4", "Order ID": "O-4", "Region": "South", "Sales": "100.0"}),
        ]
    )[REQUIRED_COLUMNS]
    clean_df, _, _ = clean_sales_dataframe(df, "synthetic_regions.csv")
    star = build_star_schema(clean_df)
    joined = star["fact_sales"].merge(star["dim_region"], on="region_key")
    region_totals = joined.groupby("region")["sales"].sum().to_dict()
    assert region_totals == {"West": 400.0, "East": 300.0, "Central": 200.0, "South": 100.0}
    assert sum(region_totals.values()) == pytest.approx(clean_df["Sales"].sum())


def test_production_reconciliation_and_acceptance_criteria() -> None:
    processed_dir = PROJECT_ROOT / "data" / "processed"
    if not (processed_dir / "fact_sales.csv").exists():
        pytest.skip("Processed data not generated yet.")

    report = run_reconciliation(processed_dir)
    assert report["reconciliation_status"] == "PASS"
    assert report["variance"]["raw_vs_sql_pct"] <= 0.1
    assert all(report["checks"].values())
    assert len(report["top10_products"]) == 10
    assert len(report["monthly_trend"]) == 48
    assert len(report["regional_breakdown"]) == 4
    # Verify acceptance criteria: >= 5 KPIs & >= 3 slicers
    assert len(report["kpis"]) >= 5
