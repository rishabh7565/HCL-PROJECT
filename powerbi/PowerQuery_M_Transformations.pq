// ============================================================================
// PowerQuery_M_Transformations.pq
// Power Query (M) Templates for Loading Star Schema CSVs into Power BI Desktop
// Update ProjectRoot parameter to your local repository path.
// ============================================================================

// Parameter: ProjectRoot = "C:\path\to\supplier-delivery-performance-dashboard\data\processed\"

// --- 1. fact_purchase_orders ---
let
    Source = Csv.Document(File.Contents(ProjectRoot & "fact_purchase_orders.csv"), [Delimiter=",", Columns=27, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedTable = Table.TransformColumnTypes(PromotedHeaders, {
        {"po_line_id", type text},
        {"po_number", type text},
        {"supplier_id", type text},
        {"item_id", type text},
        {"warehouse_id", type text},
        {"order_date_key", Int64.Type},
        {"promised_date_key", Int64.Type},
        {"actual_date_key", Int64.Type},
        {"order_date", type date},
        {"promised_date", type date},
        {"actual_delivery_date", type date},
        {"qty_ordered", Int64.Type},
        {"qty_delivered", Int64.Type},
        {"capped_qty_delivered", Int64.Type},
        {"unit_price", type number},
        {"order_value", type number},
        {"delivered_value", type number},
        {"days_variance", Int64.Type},
        {"delivery_status", type text},
        {"is_due_for_eval", Int64.Type},
        {"is_on_time", Int64.Type},
        {"is_in_full", Int64.Type},
        {"is_otif", Int64.Type},
        {"is_early", Int64.Type},
        {"is_partial", Int64.Type},
        {"is_missing_delivery_date", Int64.Type},
        {"data_quality_flag", type text}
    })
in
    TypedTable

// --- 2. dim_supplier ---
let
    Source = Csv.Document(File.Contents(ProjectRoot & "dim_supplier.csv"), [Delimiter=",", Columns=6, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedTable = Table.TransformColumnTypes(PromotedHeaders, {
        {"supplier_id", type text},
        {"supplier_name", type text},
        {"region", type text},
        {"category_focus", type text},
        {"contract_tier", type text},
        {"sla_lead_time_days", Int64.Type}
    })
in
    TypedTable

// --- 3. dim_item ---
let
    Source = Csv.Document(File.Contents(ProjectRoot & "dim_item.csv"), [Delimiter=",", Columns=5, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedTable = Table.TransformColumnTypes(PromotedHeaders, {
        {"item_id", type text},
        {"sku_code", type text},
        {"item_name", type text},
        {"item_category", type text},
        {"standard_unit_cost", type number}
    })
in
    TypedTable

// --- 4. dim_warehouse ---
let
    Source = Csv.Document(File.Contents(ProjectRoot & "dim_warehouse.csv"), [Delimiter=",", Columns=4, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedTable = Table.TransformColumnTypes(PromotedHeaders, {
        {"warehouse_id", type text},
        {"warehouse_name", type text},
        {"region", type text},
        {"city", type text}
    })
in
    TypedTable

// --- 5. dim_date ---
let
    Source = Csv.Document(File.Contents(ProjectRoot & "dim_date.csv"), [Delimiter=",", Columns=8, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedTable = Table.TransformColumnTypes(PromotedHeaders, {
        {"date_key", Int64.Type},
        {"full_date", type date},
        {"year_num", Int64.Type},
        {"quarter_num", Int64.Type},
        {"month_num", Int64.Type},
        {"month_name", type text},
        {"year_month", type text},
        {"week_of_year", Int64.Type}
    })
in
    TypedTable
