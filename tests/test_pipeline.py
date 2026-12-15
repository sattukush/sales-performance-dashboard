from pathlib import Path
import sys
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "retail_customer_sales_dataset.csv"
sys.path.insert(0, str(ROOT / "python"))
from clean_and_model import build

def test_dataset_etl_and_audit():
    if not RAW.exists():
        pytest.skip("Add the supplied CSV to data/raw before running the dataset ETL test.")
    audit = build()
    df = pd.read_csv(ROOT / "data" / "processed" / "cleaned_sales.csv")
    assert audit["raw_rows"] == 7084
    assert audit["exact_duplicate_rows_removed"] == 61
    assert len(df) == 7023
    assert df["Transaction_ID"].nunique() == 7000
    assert df["Customer_ID"].nunique() == 1576
    assert df["Product"].nunique() == 25
    assert (df["Sales"] - df["Cost"] - df["Profit"]).abs().max() < 0.01

def test_quality_flags_exist():
    processed = ROOT / "data" / "processed" / "cleaned_sales.csv"
    if not processed.exists():
        pytest.skip("Run the ETL after adding the supplied CSV.")
    df = pd.read_csv(processed)
    assert {"Age_Quality_Flag","Discount_Quality_Flag","Delivery_Date_Missing_Flag"} <= set(df.columns)
