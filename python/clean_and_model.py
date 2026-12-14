"""ETL & Data Cleaning Pipeline for Sales Performance Dashboard.

Reads raw retail sales CSV, validates schema and business rules, quarantines
malformed/null/duplicate/negative records, builds a normalized Star Schema
(dim_date, dim_customer, dim_product, dim_region, fact_sales), and emits a
structured JSON audit summary for cross-layer reconciliation.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


REQUIRED_COLUMNS = [
    "Row ID",
    "Order ID",
    "Order Date",
    "Ship Date",
    "Ship Mode",
    "Customer ID",
    "Customer Name",
    "Segment",
    "Country",
    "City",
    "State",
    "Postal Code",
    "Region",
    "Product ID",
    "Category",
    "Sub-Category",
    "Product Name",
    "Sales",
    "Quantity",
    "Discount",
    "Profit",
]

CRITICAL_NON_NULL_COLUMNS = [
    "Order ID",
    "Order Date",
    "Ship Date",
    "Customer ID",
    "Product ID",
    "Region",
    "Sales",
    "Quantity",
]


@dataclass
class DataQualityMetrics:
    """Audit metrics emitted by the cleaning pipeline."""

    run_timestamp_utc: str
    source_file: str
    raw_row_count: int
    raw_exact_duplicates: int
    raw_valid_order_rows_sales_sum: float
    rejected_null_critical_rows: int
    rejected_invalid_date_rows: int
    rejected_negative_or_zero_sales_rows: int
    rejected_invalid_quantity_rows: int
    rejected_invalid_discount_rows: int
    rejected_ship_before_order_rows: int
    rejected_business_duplicate_rows: int
    total_rejected_rows: int
    imputed_postal_code_rows: int
    cleaned_row_count: int
    cleaned_sales_sum: float
    cleaned_profit_sum: float
    cleaned_quantity_sum: int
    cleaned_unique_orders: int
    sales_variance_abs: float
    sales_variance_pct: float
    within_reconciliation_tolerance: bool
    dim_date_rows: int
    dim_customer_rows: int
    dim_product_rows: int
    dim_region_rows: int
    fact_sales_rows: int


def _fix_mojibake(value: Any) -> Any:
    """Clean common Latin-1/UTF-8 mojibake artifacts and trim whitespace."""
    if not isinstance(value, str):
        return value
    cleaned = value.replace("\u00c2\u00a0", " ").replace("\u00a0", " ").replace("Â", "")
    return " ".join(cleaned.split())


def load_raw_csv(csv_path: Path) -> pd.DataFrame:
    """Load raw CSV with UTF-8/Latin-1 fallback and validate required columns."""
    last_err: Exception | None = None
    for encoding in ("utf-8-sig", "utf-8", "latin1"):
        try:
            df = pd.read_csv(csv_path, encoding=encoding, dtype=str, keep_default_na=True)
            break
        except UnicodeDecodeError as exc:
            last_err = exc
    else:
        raise ValueError(f"Unable to decode {csv_path}: {last_err}")

    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns in {csv_path}: {missing}")

    # Normalize string whitespace and mojibake across all object columns
    for col in df.columns:
        df[col] = df[col].map(_fix_mojibake)
        df[col] = df[col].replace({"": np.nan, "nan": np.nan, "None": np.nan, "NULL": np.nan})

    return df


def _parse_dates_strict(series: pd.Series) -> pd.Series:
    """Parse mixed retail date strings safely; unparseable values become NaT."""
    return pd.to_datetime(series, errors="coerce", format="mixed")


def clean_sales_dataframe(
    raw_df: pd.DataFrame, source_name: str = "raw.csv"
) -> tuple[pd.DataFrame, pd.DataFrame, DataQualityMetrics]:
    """Validate, quarantine invalid records, deduplicate, and standardize types."""
    df = raw_df.copy()
    raw_row_count = len(df)
    raw_exact_duplicates = int(df.duplicated().sum())

    # Coerce raw numeric sales purely for baseline reconciliation reference
    raw_sales_numeric = pd.to_numeric(df["Sales"], errors="coerce")
    raw_valid_sales_sum = float(raw_sales_numeric[raw_sales_numeric > 0].sum())

    rejected_frames: list[pd.DataFrame] = []

    def quarantine(mask: pd.Series, reason: str) -> None:
        nonlocal df
        if mask.any():
            bad = df.loc[mask].copy()
            bad["rejection_reason"] = reason
            rejected_frames.append(bad)
            df = df.loc[~mask].copy()

    # 1. Quarantine rows missing critical business fields
    null_critical_mask = df[CRITICAL_NON_NULL_COLUMNS].isnull().any(axis=1)
    rejected_null_critical = int(null_critical_mask.sum())
    quarantine(null_critical_mask, "NULL_CRITICAL_FIELD")

    # 2. Parse & validate numeric fields
    df["_sales_num"] = pd.to_numeric(df["Sales"], errors="coerce")
    df["_qty_num"] = pd.to_numeric(df["Quantity"], errors="coerce")
    df["_discount_num"] = pd.to_numeric(df["Discount"], errors="coerce").fillna(0.0)
    df["_profit_num"] = pd.to_numeric(df["Profit"], errors="coerce")

    neg_sales_mask = df["_sales_num"].isnull() | (df["_sales_num"] <= 0)
    rejected_neg_sales = int(neg_sales_mask.sum())
    quarantine(neg_sales_mask, "NEGATIVE_OR_INVALID_SALES")

    bad_qty_mask = (
        df["_qty_num"].isnull()
        | (df["_qty_num"] <= 0)
        | (df["_qty_num"] % 1 != 0)
    )
    rejected_bad_qty = int(bad_qty_mask.sum())
    quarantine(bad_qty_mask, "INVALID_QUANTITY")

    bad_discount_mask = (df["_discount_num"] < 0) | (df["_discount_num"] > 1)
    rejected_bad_discount = int(bad_discount_mask.sum())
    quarantine(bad_discount_mask, "INVALID_DISCOUNT_RANGE")

    # 3. Parse & validate dates
    df["_order_dt"] = _parse_dates_strict(df["Order Date"])
    df["_ship_dt"] = _parse_dates_strict(df["Ship Date"])

    bad_date_mask = df["_order_dt"].isnull() | df["_ship_dt"].isnull()
    rejected_bad_dates = int(bad_date_mask.sum())
    quarantine(bad_date_mask, "INVALID_DATE_FORMAT")

    ship_before_order_mask = df["_ship_dt"] < df["_order_dt"]
    rejected_ship_before = int(ship_before_order_mask.sum())
    quarantine(ship_before_order_mask, "SHIP_DATE_BEFORE_ORDER_DATE")

    # 4. Deduplicate exact & business-key duplicates
    # Business key for an order line item: Order ID + Product ID + Sales + Quantity + Discount
    dup_subset = ["Order ID", "Product ID", "_sales_num", "_qty_num", "_discount_num"]
    dup_mask = df.duplicated(subset=dup_subset, keep="first")
    rejected_dups = int(dup_mask.sum())
    quarantine(dup_mask, "DUPLICATE_ORDER_LINE")

    # 5. Standardize & impute non-critical metadata
    df["Row ID"] = pd.to_numeric(df["Row ID"], errors="coerce").fillna(0).astype(int)
    df["Order Date"] = df["_order_dt"].dt.strftime("%Y-%m-%d")
    df["Ship Date"] = df["_ship_dt"].dt.strftime("%Y-%m-%d")
    df["Sales"] = df["_sales_num"].round(4)
    df["Quantity"] = df["_qty_num"].astype(int)
    df["Discount"] = df["_discount_num"].round(4)
    df["Profit"] = df["_profit_num"].fillna(0.0).round(4)

    # Postal code cleanup: strip trailing '.0' and impute Burlington, VT -> 05401
    postal_series = df["Postal Code"].astype("string").str.replace(r"\.0$", "", regex=True)
    missing_postal_mask = postal_series.isna() | (postal_series == "<NA>")
    imputed_postal_count = int(missing_postal_mask.sum())

    burlington_mask = missing_postal_mask & (df["City"] == "Burlington") & (df["State"] == "Vermont")
    postal_series = postal_series.mask(burlington_mask, "05401")
    postal_series = postal_series.fillna("00000").str.zfill(5)
    df["Postal Code"] = postal_series.astype(str)

    # Fill optional text nulls cleanly
    for opt_col in ("Country", "Ship Mode", "Segment", "Category", "Sub-Category", "Product Name", "Customer Name", "City", "State"):
        df[opt_col] = df[opt_col].fillna("Unknown")

    df["Profit Margin %"] = np.where(
        df["Sales"] > 0, np.round((df["Profit"] / df["Sales"]) * 100.0, 2), 0.0
    )
    df["Ship Days"] = (df["_ship_dt"] - df["_order_dt"]).dt.days.astype(int)

    helper_cols = ["_sales_num", "_qty_num", "_discount_num", "_profit_num", "_order_dt", "_ship_dt"]
    clean_df = df.drop(columns=helper_cols).reset_index(drop=True)

    if rejected_frames:
        rejected_df = pd.concat(rejected_frames, ignore_index=True)
        for col in helper_cols:
            if col in rejected_df.columns:
                rejected_df = rejected_df.drop(columns=[col])
    else:
        rejected_df = pd.DataFrame(columns=list(raw_df.columns) + ["rejection_reason"])

    cleaned_sales_sum = float(clean_df["Sales"].sum())
    variance_abs = abs(cleaned_sales_sum - raw_valid_sales_sum)
    variance_pct = (variance_abs / raw_valid_sales_sum * 100.0) if raw_valid_sales_sum > 0 else 0.0

    metrics = DataQualityMetrics(
        run_timestamp_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        source_file=source_name,
        raw_row_count=raw_row_count,
        raw_exact_duplicates=raw_exact_duplicates,
        raw_valid_order_rows_sales_sum=round(raw_valid_sales_sum, 4),
        rejected_null_critical_rows=rejected_null_critical,
        rejected_invalid_date_rows=rejected_bad_dates,
        rejected_negative_or_zero_sales_rows=rejected_neg_sales,
        rejected_invalid_quantity_rows=rejected_bad_qty,
        rejected_invalid_discount_rows=rejected_bad_discount,
        rejected_ship_before_order_rows=rejected_ship_before,
        rejected_business_duplicate_rows=rejected_dups,
        total_rejected_rows=len(rejected_df),
        imputed_postal_code_rows=imputed_postal_count,
        cleaned_row_count=len(clean_df),
        cleaned_sales_sum=round(cleaned_sales_sum, 4),
        cleaned_profit_sum=round(float(clean_df["Profit"].sum()), 4),
        cleaned_quantity_sum=int(clean_df["Quantity"].sum()),
        cleaned_unique_orders=int(clean_df["Order ID"].nunique()),
        sales_variance_abs=round(variance_abs, 4),
        sales_variance_pct=round(variance_pct, 6),
        within_reconciliation_tolerance=bool(variance_pct <= 0.1),
        dim_date_rows=0,
        dim_customer_rows=0,
        dim_product_rows=0,
        dim_region_rows=0,
        fact_sales_rows=0,
    )
    return clean_df, rejected_df, metrics


def build_star_schema(clean_df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Transform cleaned flat sales dataframe into normalized Star Schema tables."""
    # 1. dim_date covering all order & ship dates
    all_dates = pd.to_datetime(
        pd.concat([clean_df["Order Date"], clean_df["Ship Date"]]).unique()
    )
    all_dates_sorted = pd.Series(all_dates).sort_values().reset_index(drop=True)
    dim_date = pd.DataFrame(
        {
            "date_key": all_dates_sorted.dt.strftime("%Y%m%d").astype(int),
            "full_date": all_dates_sorted.dt.strftime("%Y-%m-%d"),
            "year": all_dates_sorted.dt.year.astype(int),
            "quarter": all_dates_sorted.dt.quarter.astype(int),
            "quarter_label": "Q"
            + all_dates_sorted.dt.quarter.astype(str)
            + " "
            + all_dates_sorted.dt.year.astype(str),
            "month_num": all_dates_sorted.dt.month.astype(int),
            "month_name": all_dates_sorted.dt.strftime("%b"),
            "year_month": all_dates_sorted.dt.strftime("%Y-%m"),
            "day_of_month": all_dates_sorted.dt.day.astype(int),
            "day_of_week": all_dates_sorted.dt.strftime("%a"),
            "is_weekend": all_dates_sorted.dt.day_of_week.isin([5, 6]).astype(int),
        }
    )

    # 2. dim_customer (deduplicated on Customer ID)
    dim_customer = (
        clean_df[["Customer ID", "Customer Name", "Segment"]]
        .drop_duplicates(subset=["Customer ID"], keep="first")
        .sort_values("Customer ID")
        .reset_index(drop=True)
    )
    dim_customer.insert(0, "customer_key", range(1, len(dim_customer) + 1))
    dim_customer = dim_customer.rename(
        columns={
            "Customer ID": "customer_id",
            "Customer Name": "customer_name",
            "Segment": "segment",
        }
    )

    # 3. dim_product (deduplicated on Product ID; handle rare name variations deterministically)
    dim_product = (
        clean_df[["Product ID", "Product Name", "Category", "Sub-Category"]]
        .drop_duplicates(subset=["Product ID"], keep="first")
        .sort_values("Product ID")
        .reset_index(drop=True)
    )
    dim_product.insert(0, "product_key", range(1, len(dim_product) + 1))
    dim_product = dim_product.rename(
        columns={
            "Product ID": "product_id",
            "Product Name": "product_name",
            "Category": "category",
            "Sub-Category": "sub_category",
        }
    )

    # 4. dim_region (unique geographic grain: Country, Region, State, City, Postal Code)
    dim_region = (
        clean_df[["Country", "Region", "State", "City", "Postal Code"]]
        .drop_duplicates()
        .sort_values(["Region", "State", "City", "Postal Code"])
        .reset_index(drop=True)
    )
    dim_region.insert(0, "region_key", range(1, len(dim_region) + 1))
    dim_region = dim_region.rename(
        columns={
            "Country": "country",
            "Region": "region",
            "State": "state",
            "City": "city",
            "Postal Code": "postal_code",
        }
    )

    # 5. fact_sales (join surrogate keys)
    fact = clean_df.merge(
        dim_customer[["customer_key", "customer_id"]],
        left_on="Customer ID",
        right_on="customer_id",
        how="left",
    ).merge(
        dim_product[["product_key", "product_id"]],
        left_on="Product ID",
        right_on="product_id",
        how="left",
    ).merge(
        dim_region[["region_key", "country", "region", "state", "city", "postal_code"]],
        left_on=["Country", "Region", "State", "City", "Postal Code"],
        right_on=["country", "region", "state", "city", "postal_code"],
        how="left",
    )

    fact["order_date_key"] = pd.to_datetime(fact["Order Date"]).dt.strftime("%Y%m%d").astype(int)
    fact["ship_date_key"] = pd.to_datetime(fact["Ship Date"]).dt.strftime("%Y%m%d").astype(int)

    fact_sales = pd.DataFrame(
        {
            "sales_fact_id": range(1, len(fact) + 1),
            "row_id": fact["Row ID"].astype(int),
            "order_id": fact["Order ID"],
            "order_date_key": fact["order_date_key"],
            "ship_date_key": fact["ship_date_key"],
            "customer_key": fact["customer_key"].astype(int),
            "product_key": fact["product_key"].astype(int),
            "region_key": fact["region_key"].astype(int),
            "ship_mode": fact["Ship Mode"],
            "sales": fact["Sales"],
            "quantity": fact["Quantity"],
            "discount": fact["Discount"],
            "profit": fact["Profit"],
            "profit_margin_pct": fact["Profit Margin %"],
            "ship_days": fact["Ship Days"],
        }
    )

    return {
        "dim_date": dim_date,
        "dim_customer": dim_customer,
        "dim_product": dim_product,
        "dim_region": dim_region,
        "fact_sales": fact_sales,
    }


def run_pipeline(input_csv: Path, output_dir: Path) -> DataQualityMetrics:
    """Execute end-to-end load -> clean -> star schema -> export."""
    output_dir.mkdir(parents=True, exist_ok=True)
    raw_df = load_raw_csv(input_csv)
    clean_df, rejected_df, metrics = clean_sales_dataframe(raw_df, source_name=str(input_csv))
    star_tables = build_star_schema(clean_df)

    metrics.dim_date_rows = len(star_tables["dim_date"])
    metrics.dim_customer_rows = len(star_tables["dim_customer"])
    metrics.dim_product_rows = len(star_tables["dim_product"])
    metrics.dim_region_rows = len(star_tables["dim_region"])
    metrics.fact_sales_rows = len(star_tables["fact_sales"])

    clean_df.to_csv(output_dir / "clean_sales.csv", index=False)
    rejected_df.to_csv(output_dir / "rejected_rows.csv", index=False)
    for table_name, table_df in star_tables.items():
        table_df.to_csv(output_dir / f"{table_name}.csv", index=False)

    (output_dir / "dq_audit_summary.json").write_text(
        json.dumps(asdict(metrics), indent=2), encoding="utf-8"
    )
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description="Clean retail sales CSV and build Star Schema.")
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("data/raw/superstore_sales_raw.csv"),
        help="Path to raw retail sales CSV.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/processed"),
        help="Directory to write cleaned CSVs and star-schema tables.",
    )
    args = parser.parse_args()
    metrics = run_pipeline(args.input, args.output)
    print(json.dumps(asdict(metrics), indent=2))


if __name__ == "__main__":
    main()
