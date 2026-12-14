# Power BI Dashboard Build & `.pbix` Export Guide

Because Power BI Desktop (`.pbix`) is a Windows GUI application that compiles the proprietary XVelocity in-memory model on save, this repository ships both:
1. A **Power BI Project (`SalesPerformanceDashboard.pbip`)** with Semantic Model TMDL definitions (`tables`, `relationships`, `DAX measures`) and Report scaffolding.
2. An interactive **Streamlit/Plotly Dashboard Preview** (`dashboard_preview/app.py`) for immediate cross-platform verification.

---

## How to Generate the Native `.pbix` in Power BI Desktop

1. **Open Project:**
   - Launch **Microsoft Power BI Desktop** (enable *Power BI Project (.pbip) save option* in `Options -> Preview features` if using an older release).
   - Open `powerbi/SalesPerformanceDashboard.pbip`, **OR** click `Get Data -> Text/CSV` and import the 5 tables from `data/processed/`:
     - `fact_sales.csv`
     - `dim_date.csv`
     - `dim_customer.csv`
     - `dim_product.csv`
     - `dim_region.csv`
   - *(Optional Oracle Mode)* Use `Get Data -> Oracle database` pointing to `VW_FACT_SALES_DENORM` or the 5 Star Schema tables created by `oracle_sql/01_ddl_star_schema.sql`.

2. **Verify Star Schema Relationships (`Model View`):**
   - `fact_sales[order_date_key]` `->` `dim_date[date_key]` (`Many-to-One`, Active)
   - `fact_sales[ship_date_key]` `->` `dim_date[date_key]` (`Many-to-One`, Inactive)
   - `fact_sales[customer_key]` `->` `dim_customer[customer_key]` (`Many-to-One`, Active)
   - `fact_sales[product_key]` `->` `dim_product[product_key]` (`Many-to-One`, Active)
   - `fact_sales[region_key]` `->` `dim_region[region_key]` (`Many-to-One`, Active)
   - Mark `dim_date` as the official **Date Table** (`full_date`).

3. **Create Hierarchies for Drill-Down:**
   - **Product Drill-Down Hierarchy:** `Category -> Sub-Category -> Product Name`
   - **Geography Drill-Down Hierarchy:** `Region -> State -> City`
   - **Calendar Drill-Down Hierarchy:** `Year -> Quarter -> Month -> Full Date`

4. **Add DAX Measures:**
   - Copy all measures from `powerbi/dax_measures.dax` into a `_Measures` table.

5. **Configure Visuals (Acceptance Criteria: >= 5 KPIs & >= 3 Slicers):**
   - **Top Slicer Bar (4 Slicers):**
     1. `dim_region[region]` (Horizontal Tile Slicer: `West`, `East`, `Central`, `South`)
     2. `dim_date[year]` (Dropdown / Tile Slicer: `2015–2018`)
     3. `dim_product[category]` (Multi-select Dropdown: `Technology`, `Furniture`, `Office Supplies`)
     4. `dim_customer[segment]` (Dropdown: `Consumer`, `Corporate`, `Home Office`)
   - **KPI Cards Row (6 Cards):** `Total Sales` (`$2.30M`), `Total Profit` (`$286.41K`), `Profit Margin %` (`12.47%`), `Total Orders` (`5,009`), `Total Units Sold` (`37,871`), `Average Order Value` (`$458.56`).
   - **Visual 1 (Line & Clustered Column Chart):** Monthly Net Sales (`dim_date[year_month]`) + `Sales 3M Moving Avg` + `MoM Sales Growth %` tooltip.
   - **Visual 2 (Clustered Bar Chart - Top 10 Products):** `dim_product[product_name]` filtered by `Product Sales Rank <= 10`, sorted descending by `[Total Sales]`.
   - **Visual 3 (Donut / Treemap - Regional Share):** `dim_region[region]` with `Total Sales` and `Regional Revenue Share %` (enable Drill-Down to `State` -> `City`).
   - **Visual 4 (Matrix / Bar with Drill-Down):** `Category -> Sub-Category -> Product Name` showing `[Total Sales]`, `[Total Profit]`, `[Profit Margin %]`, and `[Average Discount %]`.

6. **Save as `.pbix`:**
   - `File -> Save As -> SalesPerformanceDashboard.pbix`.
   - Confirm `Total Sales` on unfiltered canvas equals `$2,296,919.49` (`0.0122%` variance vs raw source).
