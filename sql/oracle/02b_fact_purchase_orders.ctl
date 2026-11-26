-- ============================================================================
-- 02b_fact_purchase_orders.ctl
-- Oracle SQL*Loader Control File for data/processed/fact_purchase_orders.csv
-- ============================================================================
OPTIONS (SKIP=1, DIRECT=FALSE, ERRORS=50)
LOAD DATA
INFILE 'data/processed/fact_purchase_orders.csv'
TRUNCATE
INTO TABLE fact_purchase_orders
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    po_line_id,
    po_number,
    supplier_id,
    item_id,
    warehouse_id,
    order_date_key,
    promised_date_key,
    actual_date_key          NULLIF actual_date_key=BLANKS,
    order_date               DATE "YYYY-MM-DD",
    promised_date            DATE "YYYY-MM-DD",
    actual_delivery_date     DATE "YYYY-MM-DD" NULLIF actual_delivery_date=BLANKS,
    qty_ordered,
    qty_delivered,
    capped_qty_delivered,
    unit_price,
    order_value,
    delivered_value,
    days_variance            NULLIF days_variance=BLANKS,
    delivery_status,
    is_due_for_eval,
    is_on_time,
    is_in_full,
    is_otif,
    is_early,
    is_partial,
    is_missing_delivery_date,
    data_quality_flag
)
