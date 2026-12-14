// ============================================================================
// File: power_query_m.m
// Purpose: Power Query M script to ingest Star Schema tables from either:
//          Mode A: Local processed CSVs (default, zero-dependency)
//          Mode B: Oracle Database Views / Tables (enterprise deployment)
// ============================================================================

// --- Parameter: DataFolderPath (update to your local repo path) ---
// Example: "D:\Python\Project\data\processed"

let
    SourceMode = "CSV", // Switch to "ORACLE" for live Oracle DB connection
    FolderPath = "D:\Python\Project\data\processed\",

    LoadCsvTable = (fileName as text) as table =>
        let
            RawCsv = Csv.Document(
                File.Contents(FolderPath & fileName),
                [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]
            ),
            Promoted = Table.PromoteHeaders(RawCsv, [PromoteAllScalars=true])
        in
            Promoted,

    // --- Fact Table: fact_sales ---
    fact_sales_raw = LoadCsvTable("fact_sales.csv"),
    fact_sales = Table.TransformColumnTypes(
        fact_sales_raw,
        {
            {"sales_fact_id", Int64.Type},
            {"row_id", Int64.Type},
            {"order_id", type text},
            {"order_date_key", Int64.Type},
            {"ship_date_key", Int64.Type},
            {"customer_key", Int64.Type},
            {"product_key", Int64.Type},
            {"region_key", Int64.Type},
            {"ship_mode", type text},
            {"sales", type number},
            {"quantity", Int64.Type},
            {"discount", Percentage.Type},
            {"profit", type number},
            {"profit_margin_pct", type number},
            {"ship_days", Int64.Type}
        }
    )
in
    fact_sales

/*
// --- Enterprise Oracle DB Connector Alternative ---
let
    OracleSource = Oracle.Database("localhost:1521/XEPDB1", [HierarchicalNavigation=true]),
    Schema = OracleSource{[Schema="SALES_DW"]}[Data],
    FACT_SALES = Schema{[Name="FACT_SALES"]}[Data]
in
    FACT_SALES
*/
