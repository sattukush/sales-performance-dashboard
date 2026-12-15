"""ETL and quality audit for the Retail Customer Sales dataset."""
from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "retail_customer_sales_dataset.csv"
OUT = ROOT / "data" / "processed"
REQUIRED = ["Transaction_ID","Customer_ID","Order_Date","Delivery_Date","Age","Gender","Income","Region","State","City","Customer_Segment","Product_Category","Product","Quantity","Unit_Price","Discount","Sales","Cost","Profit","Payment_Method","Delivery_Mode","Customer_Rating","Satisfaction_Level","Returned"]

def build():
    df = pd.read_csv(RAW)
    missing = sorted(set(REQUIRED) - set(df.columns))
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    raw_rows = len(df)
    duplicates = int(df.duplicated().sum())
    df = df.drop_duplicates().copy()
    text_cols = ["Gender","Region","Customer_Segment","Product_Category","Payment_Method","Delivery_Mode","Satisfaction_Level","Returned"]
    for col in text_cols:
        df[col] = df[col].astype("string").str.strip()
    df["Region"] = df["Region"].str.lower().replace({"sth":"south","nort":"north"}).str.title()
    df["Gender"] = df["Gender"].str.upper().replace({"M":"MALE","F":"FEMALE"}).str.title()
    for col in ["Order_Date","Delivery_Date"]:
        df[col] = pd.to_datetime(df[col], format="mixed", errors="coerce")
    numeric = ["Age","Income","Quantity","Unit_Price","Discount","Sales","Cost","Profit","Customer_Rating"]
    for col in numeric:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["Age_Quality_Flag"] = ((df["Age"] < 0) | (df["Age"] > 100)).fillna(False)
    df["Discount_Quality_Flag"] = ((df["Discount"] < 0) | (df["Discount"] > 1)).fillna(False)
    df["Delivery_Date_Missing_Flag"] = df["Delivery_Date"].isna()
    df["Order_Year"] = df["Order_Date"].dt.year
    df["Order_Month"] = df["Order_Date"].dt.month
    df["Year_Month"] = df["Order_Date"].dt.strftime("%Y-%m")
    df["Profit_Margin_Pct"] = (df["Profit"] / df["Sales"] * 100).where(df["Sales"] != 0)
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "cleaned_sales.csv", index=False, date_format="%Y-%m-%d")
    audit = {
        "source_file": "data/raw/retail_customer_sales_dataset.csv",
        "raw_rows": raw_rows, "raw_columns": 24,
        "exact_duplicate_rows_removed": duplicates, "cleaned_rows": len(df),
        "unique_transactions": int(df["Transaction_ID"].nunique()),
        "unique_customers": int(df["Customer_ID"].nunique()),
        "unique_products": int(df["Product"].nunique()),
        "product_categories": int(df["Product_Category"].nunique()),
        "missing_age_values": int(df["Age"].isna().sum()),
        "age_out_of_range_rows": int(((df["Age"] < 0) | (df["Age"] > 100)).sum()),
        "missing_discount_values": int(df["Discount"].isna().sum()),
        "discount_out_of_range_rows": int(((df["Discount"] < 0) | (df["Discount"] > 1)).sum()),
        "missing_delivery_dates": int(df["Delivery_Date"].isna().sum()),
        "sales_total": round(float(df["Sales"].sum()), 2),
        "cost_total": round(float(df["Cost"].sum()), 2),
        "profit_total": round(float(df["Profit"].sum()), 2),
        "quantity_total": int(df["Quantity"].sum()),
        "sales_cost_profit_max_abs_difference": float((df["Sales"]-df["Cost"]-df["Profit"]).abs().max()),
        "notes": ["Transaction_ID is not unique at row level.",
                  "Exact duplicate rows are removed.",
                  "Out-of-range age/discount values and missing delivery dates are flagged, not deleted.",
                  "Region spelling/case and M/F gender variants are standardized."]
    }
    (OUT / "quality_audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    return audit

if __name__ == "__main__":
    print(json.dumps(build(), indent=2))
