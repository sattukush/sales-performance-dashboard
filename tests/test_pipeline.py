from pathlib import Path
import sys
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
from clean_and_model import build

def test_dataset_etl_and_audit():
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
    df = pd.read_csv(ROOT / "data" / "processed" / "cleaned_sales.csv")
    assert {"Age_Quality_Flag","Discount_Quality_Flag","Delivery_Date_Missing_Flag"} <= set(df.columns)
