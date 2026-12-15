"""Streamlit dashboard for the Retail Customer Sales dataset."""
from pathlib import Path
import json
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Retail Sales Performance Dashboard", page_icon="📊", layout="wide")
ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "processed" / "cleaned_sales.csv"
if not DATA.exists():
    st.error("Processed data not found. Add data/raw/retail_customer_sales_dataset.csv and run python python/clean_and_model.py")
    st.stop()
df = pd.read_csv(DATA, parse_dates=["Order_Date", "Delivery_Date"])
st.title("Retail Sales Performance Dashboard")
st.caption("Retail Customer Sales dataset | sales, profit, customers and product performance")
st.sidebar.header("Filters")
regions = st.sidebar.multiselect("Region", sorted(df.Region.dropna().unique()), default=sorted(df.Region.dropna().unique()))
categories = st.sidebar.multiselect("Product category", sorted(df.Product_Category.dropna().unique()), default=sorted(df.Product_Category.dropna().unique()))
segments = st.sidebar.multiselect("Customer segment", sorted(df.Customer_Segment.dropna().unique()), default=sorted(df.Customer_Segment.dropna().unique()))
months = st.sidebar.multiselect("Order month", sorted(df.Year_Month.dropna().unique()), default=sorted(df.Year_Month.dropna().unique()))
f = df[df.Region.isin(regions) & df.Product_Category.isin(categories) & df.Customer_Segment.isin(segments) & df.Year_Month.isin(months)]
if f.empty:
    st.warning("No records match these filters.")
    st.stop()
sales, profit = f.Sales.sum(), f.Profit.sum()
margin = profit / sales * 100 if sales else 0
metrics = [("Total sales",f"₹{sales:,.2f}"),("Total profit",f"₹{profit:,.2f}"),("Profit margin",f"{margin:.2f}%"),("Transactions",f"{f.Transaction_ID.nunique():,}"),("Customers",f"{f.Customer_ID.nunique():,}"),("Units sold",f"{f.Quantity.sum():,.0f}")]
for col,(label,value) in zip(st.columns(6),metrics):
    col.metric(label,value)
tab1,tab2,tab3=st.tabs(["Overview","Product & customer analysis","Data quality"])
with tab1:
    a,b=st.columns(2)
    monthly=f.groupby("Year_Month",as_index=False).agg(Sales=("Sales","sum"),Profit=("Profit","sum")).sort_values("Year_Month")
    a.plotly_chart(px.line(monthly,x="Year_Month",y=["Sales","Profit"],markers=True,title="Monthly sales and profit"),use_container_width=True)
    reg=f.groupby("Region",as_index=False).Sales.sum()
    b.plotly_chart(px.pie(reg,names="Region",values="Sales",hole=.45,title="Sales by region"),use_container_width=True)
    c,d=st.columns(2)
    cat=f.groupby("Product_Category",as_index=False).Sales.sum()
    c.plotly_chart(px.bar(cat,x="Product_Category",y="Sales",title="Sales by category"),use_container_width=True)
    states=f.groupby("State",as_index=False).Sales.sum().nlargest(10,"Sales")
    d.plotly_chart(px.bar(states,x="State",y="Sales",title="Top 10 states by sales"),use_container_width=True)
with tab2:
    a,b=st.columns(2)
    top=f.groupby("Product",as_index=False).Sales.sum().nlargest(10,"Sales")
    a.plotly_chart(px.bar(top,x="Sales",y="Product",orientation="h",title="Top products by sales"),use_container_width=True)
    seg=f.groupby("Customer_Segment",as_index=False).agg(Sales=("Sales","sum"),Profit=("Profit","sum"))
    b.plotly_chart(px.bar(seg,x="Customer_Segment",y=["Sales","Profit"],barmode="group",title="Segment performance"),use_container_width=True)
    st.dataframe(f.groupby("Satisfaction_Level",dropna=False).agg(Records=("Transaction_ID","size"),Sales=("Sales","sum")).reset_index(),use_container_width=True)
with tab3:
    audit=json.loads((ROOT/"data"/"processed"/"quality_audit.json").read_text(encoding="utf-8"))
    st.json(audit)
    st.caption("Age, discount and missing delivery-date anomalies are retained with flags.")
    st.dataframe(f[["Transaction_ID","Customer_ID","Age","Discount","Delivery_Date","Age_Quality_Flag","Discount_Quality_Flag","Delivery_Date_Missing_Flag"]].head(100),use_container_width=True)
