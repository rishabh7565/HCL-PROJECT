-- ============================================================================
-- 03_views_supplier_scorecards.sql
-- Oracle Analytical Views for Supplier Delivery Performance & OTIF Scorecards
-- Cut-off evaluation date: DATE '2026-01-15'
-- ============================================================================

-- ----------------------------------------------------------------------------
-- View 1: VW_PO_DELIVERY_CLASSIFIED
-- Recomputes and audits every delivery flag directly from raw dates & qtys
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_po_delivery_classified AS
SELECT
    f.po_line_id,
    f.po_number,
    f.supplier_id,
    s.supplier_name,
    s.region                    AS supplier_region,
    s.contract_tier,
    f.item_id,
    i.item_category,
    f.warehouse_id,
    w.warehouse_name,
    f.order_date,
    f.promised_date,
    f.actual_delivery_date,
    d_prom.year_month           AS promised_year_month,
    d_prom.quarter_num          AS promised_quarter,
    f.qty_ordered,
    f.qty_delivered,
    LEAST(f.qty_delivered, f.qty_ordered) AS sql_capped_qty_delivered,
    f.order_value,
    f.delivered_value,
    CASE
        WHEN f.actual_delivery_date IS NOT NULL
        THEN TRUNC(f.actual_delivery_date) - TRUNC(f.promised_date)
        ELSE NULL
    END AS sql_days_variance,
    CASE
        WHEN f.actual_delivery_date IS NULL AND f.promised_date > DATE '2026-01-15' THEN 0
        ELSE 1
    END AS sql_is_due_for_eval,
    CASE
        WHEN f.actual_delivery_date IS NOT NULL
         AND TRUNC(f.actual_delivery_date) <= TRUNC(f.promised_date)
        THEN 1 ELSE 0
    END AS sql_is_on_time,
    CASE
        WHEN f.actual_delivery_date IS NOT NULL
         AND f.qty_delivered >= f.qty_ordered
        THEN 1 ELSE 0
    END AS sql_is_in_full,
    CASE
        WHEN f.actual_delivery_date IS NOT NULL
         AND TRUNC(f.actual_delivery_date) <= TRUNC(f.promised_date)
         AND f.qty_delivered >= f.qty_ordered
        THEN 1 ELSE 0
    END AS sql_is_otif,
    CASE
        WHEN f.actual_delivery_date IS NOT NULL
         AND TRUNC(f.actual_delivery_date) < TRUNC(f.promised_date)
        THEN 1 ELSE 0
    END AS sql_is_early,
    CASE
        WHEN f.actual_delivery_date IS NOT NULL
         AND f.qty_delivered < f.qty_ordered
        THEN 1 ELSE 0
    END AS sql_is_partial,
    CASE
        WHEN f.actual_delivery_date IS NULL THEN 1 ELSE 0
    END AS sql_is_missing_date,
    f.delivery_status,
    f.data_quality_flag
FROM fact_purchase_orders f
JOIN dim_supplier  s      ON f.supplier_id = s.supplier_id
JOIN dim_item      i      ON f.item_id = i.item_id
JOIN dim_warehouse w      ON f.warehouse_id = w.warehouse_id
JOIN dim_date      d_prom ON f.promised_date_key = d_prom.date_key;

-- ----------------------------------------------------------------------------
-- View 2: VW_SUPPLIER_KPI_SCORECARD
-- Aggregates all 5 suppliers' due PO KPIs (matching Python & DAX formulas)
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_supplier_kpi_scorecard AS
WITH due_lines AS (
    SELECT *
    FROM vw_po_delivery_classified
    WHERE sql_is_due_for_eval = 1
),
open_future AS (
    SELECT supplier_id, COUNT(*) AS open_future_po_lines
    FROM vw_po_delivery_classified
    WHERE sql_is_due_for_eval = 0
    GROUP BY supplier_id
),
agg AS (
    SELECT
        d.supplier_id,
        d.supplier_name,
        d.supplier_region,
        d.contract_tier,
        COUNT(*)                                                    AS total_due_po_lines,
        SUM(CASE WHEN d.sql_is_missing_date = 0 THEN 1 ELSE 0 END)  AS delivered_po_lines,
        SUM(d.sql_is_missing_date)                                  AS missing_date_po_lines,
        SUM(d.sql_is_on_time)                                       AS on_time_lines,
        SUM(d.sql_is_in_full)                                       AS in_full_lines,
        SUM(d.sql_is_otif)                                          AS otif_lines,
        SUM(d.sql_is_early)                                         AS early_lines,
        SUM(d.sql_is_partial)                                       AS partial_lines,
        SUM(d.qty_ordered)                                          AS total_qty_ordered,
        SUM(d.qty_delivered)                                        AS total_qty_delivered,
        SUM(d.sql_capped_qty_delivered)                             AS total_capped_qty_delivered,
        ROUND(SUM(d.order_value), 2)                                AS total_order_value,
        ROUND(SUM(d.delivered_value), 2)                            AS total_delivered_value,
        ROUND(AVG(d.sql_days_variance), 2)                          AS avg_days_variance,
        ROUND(SUM(d.sql_is_on_time) * 100.0 / COUNT(*), 2)          AS on_time_rate_pct,
        ROUND(SUM(d.sql_is_in_full) * 100.0 / COUNT(*), 2)          AS in_full_rate_pct,
        ROUND(SUM(d.sql_is_otif)    * 100.0 / COUNT(*), 2)          AS otif_rate_pct,
        ROUND(SUM(d.sql_capped_qty_delivered) * 100.0 / NULLIF(SUM(d.qty_ordered), 0), 2) AS fill_rate_pct,
        ROUND(SUM(d.sql_is_early)   * 100.0 / COUNT(*), 2)          AS early_delivery_rate_pct,
        ROUND(SUM(d.sql_is_partial) * 100.0 / COUNT(*), 2)          AS partial_shipment_rate_pct,
        ROUND(SUM(d.sql_is_missing_date) * 100.0 / COUNT(*), 2)     AS missing_date_rate_pct
    FROM due_lines d
    GROUP BY d.supplier_id, d.supplier_name, d.supplier_region, d.contract_tier
)
SELECT
    a.*,
    NVL(o.open_future_po_lines, 0) AS open_future_po_lines,
    ROUND(
        0.50 * a.otif_rate_pct
      + 0.25 * a.on_time_rate_pct
      + 0.25 * a.fill_rate_pct,
        2
    ) AS composite_score
FROM agg a
LEFT JOIN open_future o ON a.supplier_id = o.supplier_id;

-- ----------------------------------------------------------------------------
-- View 3: VW_SUPPLIER_RANKING
-- Ranks all 5 suppliers with documented score & tier thresholds
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_supplier_ranking AS
SELECT
    RANK() OVER (
        ORDER BY composite_score DESC, otif_rate_pct DESC, fill_rate_pct DESC, avg_days_variance ASC
    ) AS supplier_rank,
    supplier_id,
    supplier_name,
    supplier_region,
    contract_tier,
    total_due_po_lines,
    open_future_po_lines,
    on_time_rate_pct,
    in_full_rate_pct,
    otif_rate_pct,
    fill_rate_pct,
    early_delivery_rate_pct,
    partial_shipment_rate_pct,
    missing_date_rate_pct,
    avg_days_variance,
    composite_score,
    CASE
        WHEN composite_score >= 85.00 THEN 'Tier 1 - Strategic'
        WHEN composite_score >= 75.00 THEN 'Tier 2 - Preferred'
        WHEN composite_score >= 65.00 THEN 'Tier 3 - Conditional'
        ELSE 'Tier 4 - At-Risk'
    END AS performance_tier
FROM vw_supplier_kpi_scorecard;

-- ----------------------------------------------------------------------------
-- View 4: VW_SUPPLIER_MONTHLY_TREND
-- Monthly OTIF and On-Time trend per supplier
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_supplier_monthly_trend AS
SELECT
    promised_year_month,
    supplier_id,
    supplier_name,
    COUNT(*)                                            AS due_lines,
    SUM(sql_is_otif)                                    AS otif_lines,
    SUM(sql_is_on_time)                                 AS on_time_lines,
    SUM(sql_is_partial)                                 AS partial_lines,
    SUM(sql_is_early)                                   AS early_lines,
    SUM(sql_is_missing_date)                            AS missing_lines,
    ROUND(SUM(sql_is_otif) * 100.0 / COUNT(*), 2)       AS otif_rate_pct,
    ROUND(SUM(sql_is_on_time) * 100.0 / COUNT(*), 2)    AS on_time_rate_pct
FROM vw_po_delivery_classified
WHERE sql_is_due_for_eval = 1
GROUP BY promised_year_month, supplier_id, supplier_name;

-- ----------------------------------------------------------------------------
-- View 5: VW_DATA_QUALITY_EXCEPTIONS
-- Exception backlog: overdue missing dates, partial shipments, extreme early
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_data_quality_exceptions AS
SELECT
    po_line_id,
    po_number,
    supplier_id,
    supplier_name,
    warehouse_name,
    item_category,
    promised_date,
    actual_delivery_date,
    qty_ordered,
    qty_delivered,
    sql_days_variance AS days_variance,
    delivery_status,
    data_quality_flag
FROM vw_po_delivery_classified
WHERE sql_is_due_for_eval = 1
  AND (sql_is_otif = 0 OR sql_days_variance < -5);
