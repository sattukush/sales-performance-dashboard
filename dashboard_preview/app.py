"""Interactive Sales Performance Dashboard Preview (Streamlit + Plotly).

Mirrors the Power BI Star Schema, 6 KPI cards, 4 interactive slicers
(Region, Year, Category, Customer Segment), Category -> Sub-Category -> Product
and Region -> State -> City drill-downs, Top 10 Products, 48-Month Trend, and
Cross-Layer Reconciliation Audit.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


st.set_page_config(
    page_title="Sales Performance Dashboard | Satyam Kushwaha",
    page_icon="📊",
    layout="wide",
)

PROCESSED_DIR = Path(__file__).resolve().parent.parent / "data" / "processed"


@st.cache_data
def load_star_schema() -> tuple[pd.DataFrame, dict, dict]:
    fact = pd.read_csv(PROCESSED_DIR / "fact_sales.csv")
    dim_date = pd.read_csv(PROCESSED_DIR / "dim_date.csv")
    dim_cust = pd.read_csv(PROCESSED_DIR / "dim_customer.csv")
    dim_prod = pd.read_csv(PROCESSED_DIR / "dim_product.csv")
    dim_reg = pd.read_csv(PROCESSED_DIR / "dim_region.csv", dtype={"postal_code": str})

    df = (
        fact.merge(
            dim_date[["date_key", "full_date", "year", "quarter_label", "month_num", "year_month"]],
            left_on="order_date_key",
            right_on="date_key",
            how="left",
        )
        .merge(dim_cust, on="customer_key", how="left")
        .merge(dim_prod, on="product_key", how="left")
        .merge(dim_reg, on="region_key", how="left")
    )
    dq = json.loads((PROCESSED_DIR / "dq_audit_summary.json").read_text(encoding="utf-8"))
    rec = json.loads((PROCESSED_DIR / "reconciliation_report.json").read_text(encoding="utf-8"))
    return df, dq, rec


df, dq, rec = load_star_schema()

# Header
st.markdown(
    """
    <div style="background:#0F243E;padding:18px 24px;border-radius:10px;color:white;margin-bottom:16px;">
        <h2 style="margin:0;color:white;">SALES PERFORMANCE DASHBOARD — EXECUTIVE SCORECARD</h2>
        <p style="margin:4px 0 0 0;color:#CBD5E1;font-size:14px;">
            Retail & E-Commerce | Conformed Star Schema | Author: <b>Satyam Kushwaha</b> (Roll No: 2500321530175)
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

# Sidebar / Slicers (4 Interactive Slicers)
st.sidebar.header("Dashboard Slicers")
selected_regions = st.sidebar.multiselect(
    "1. Region Slicer",
    options=sorted(df["region"].unique()),
    default=sorted(df["region"].unique()),
)
selected_years = st.sidebar.multiselect(
    "2. Order Year",
    options=sorted(df["year"].unique()),
    default=sorted(df["year"].unique()),
)
selected_categories = st.sidebar.multiselect(
    "3. Product Category",
    options=sorted(df["category"].unique()),
    default=sorted(df["category"].unique()),
)
selected_segments = st.sidebar.multiselect(
    "4. Customer Segment",
    options=sorted(df["segment"].unique()),
    default=sorted(df["segment"].unique()),
)

filtered = df[
    df["region"].isin(selected_regions)
    & df["year"].isin(selected_years)
    & df["category"].isin(selected_categories)
    & df["segment"].isin(selected_segments)
]

if filtered.empty:
    st.warning("No records match the current slicer selection. Please broaden your filters.")
    st.stop()

# 6 KPI Cards
total_sales = filtered["sales"].sum()
total_profit = filtered["profit"].sum()
margin_pct = (total_profit / total_sales * 100.0) if total_sales > 0 else 0.0
total_orders = filtered["order_id"].nunique()
total_units = int(filtered["quantity"].sum())
aov = (total_sales / total_orders) if total_orders > 0 else 0.0

k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.metric("Total Net Sales", f"${total_sales:,.2f}")
k2.metric("Total Gross Profit", f"${total_profit:,.2f}")
k3.metric("Profit Margin %", f"{margin_pct:.2f}%")
k4.metric("Total Orders", f"{total_orders:,}")
k5.metric("Units Sold", f"{total_units:,}")
k6.metric("Avg Order Value", f"${aov:,.2f}")

tab_overview, tab_drilldown, tab_reconcile = st.tabs(
    ["Executive Overview", "Interactive Drill-Down", "Data Quality & Reconciliation"]
)

with tab_overview:
    col_left, col_right = st.columns([1.4, 1])

    with col_left:
        monthly = (
            filtered.groupby("year_month", as_index=False)
            .agg(monthly_sales=("sales", "sum"), monthly_profit=("profit", "sum"))
            .sort_values("year_month")
        )
        monthly["ma_3m"] = monthly["monthly_sales"].rolling(3, min_periods=1).mean()
        fig_trend = go.Figure()
        fig_trend.add_trace(
            go.Bar(
                x=monthly["year_month"],
                y=monthly["monthly_sales"],
                name="Monthly Sales",
                marker_color="#2E75B6",
            )
        )
        fig_trend.add_trace(
            go.Scatter(
                x=monthly["year_month"],
                y=monthly["ma_3m"],
                name="3M Moving Avg",
                line=dict(color="#E67E22", width=2.5),
            )
        )
        fig_trend.update_layout(
            title="Monthly Sales Trend ($) & 3-Month Moving Average",
            xaxis_title="Month",
            yaxis_title="Sales ($)",
            height=380,
            margin=dict(l=20, r=20, t=45, b=20),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        st.plotly_chart(fig_trend, use_container_width=True)

    with col_right:
        top10 = (
            filtered.groupby("product_name", as_index=False)["sales"]
            .sum()
            .sort_values("sales", ascending=False)
            .head(10)
            .sort_values("sales", ascending=True)
        )
        top10["short_name"] = top10["product_name"].str.slice(0, 36)
        fig_top10 = px.bar(
            top10,
            x="sales",
            y="short_name",
            orientation="h",
            title="Top 10 Products by Net Sales ($)",
            text_auto="$,.0f",
            color="sales",
            color_continuous_scale="Blues",
        )
        fig_top10.update_layout(
            height=380,
            coloraxis_showscale=False,
            yaxis_title="",
            xaxis_title="Sales ($)",
            margin=dict(l=10, r=20, t=45, b=20),
        )
        st.plotly_chart(fig_top10, use_container_width=True)

    c_reg, c_cat = st.columns(2)
    with c_reg:
        reg_df = filtered.groupby("region", as_index=False).agg(
            sales=("sales", "sum"), profit=("profit", "sum")
        )
        fig_reg = px.pie(
            reg_df,
            names="region",
            values="sales",
            hole=0.48,
            title="Regional Revenue Share",
            color_discrete_sequence=["#0F243E", "#2E75B6", "#16A085", "#E67E22"],
        )
        fig_reg.update_traces(textposition="inside", textinfo="percent+label")
        fig_reg.update_layout(height=340, margin=dict(l=20, r=20, t=45, b=20))
        st.plotly_chart(fig_reg, use_container_width=True)

    with c_cat:
        cat_df = filtered.groupby("category", as_index=False).agg(
            sales=("sales", "sum"), profit=("profit", "sum")
        )
        cat_df["margin_pct"] = (cat_df["profit"] / cat_df["sales"] * 100).round(2)
        fig_cat = px.bar(
            cat_df,
            x="category",
            y="sales",
            color="margin_pct",
            text_auto="$,.0f",
            title="Sales by Product Category (Color = Margin %)",
            color_continuous_scale="Teal",
        )
        fig_cat.update_layout(height=340, margin=dict(l=20, r=20, t=45, b=20))
        st.plotly_chart(fig_cat, use_container_width=True)

with tab_drilldown:
    st.subheader("Hierarchy Drill-Down (Category → Sub-Category & Region → State)")
    d1, d2 = st.columns(2)
    with d1:
        fig_sunburst_prod = px.sunburst(
            filtered,
            path=["category", "sub_category"],
            values="sales",
            color="profit",
            color_continuous_scale="RdYlGn",
            title="Product Hierarchy Drill-Down (Category → Sub-Category)",
        )
        fig_sunburst_prod.update_layout(height=440)
        st.plotly_chart(fig_sunburst_prod, use_container_width=True)
    with d2:
        fig_treemap_geo = px.treemap(
            filtered,
            path=["region", "state", "city"],
            values="sales",
            color="profit",
            color_continuous_scale="RdYlGn",
            title="Geography Drill-Down (Region → State → City)",
        )
        fig_treemap_geo.update_layout(height=440)
        st.plotly_chart(fig_treemap_geo, use_container_width=True)

with tab_reconcile:
    st.subheader("Cross-Layer Data Quality & Financial Reconciliation")
    st.success(
        f"Reconciliation Status: **{rec['reconciliation_status']}** | "
        f"Raw-to-SQL Variance: **{rec['variance']['raw_vs_sql_pct']:.6f}%** (Threshold <= 0.10%)"
    )
    layers_df = pd.DataFrame(
        [
            {"Layer": k, "Row Count": v["row_count"], "Total Sales ($)": v["total_sales"]}
            for k, v in rec["layers"].items()
        ]
    )
    st.dataframe(layers_df, use_container_width=True)
    st.json(dq)
