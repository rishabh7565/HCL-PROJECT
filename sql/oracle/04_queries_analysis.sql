-- ============================================================================
-- 04_queries_analysis.sql
-- Oracle Analytical Queries for Supplier Scorecard Verification & Deep Dive
-- ============================================================================

-- Query 1: Executive 5-Supplier Ranking & OTIF Verification Scorecard
SELECT
    supplier_rank,
    supplier_id,
    supplier_name,
    total_due_po_lines,
    on_time_rate_pct,
    in_full_rate_pct,
    otif_rate_pct,
    fill_rate_pct,
    early_delivery_rate_pct,
    partial_shipment_rate_pct,
    missing_date_rate_pct,
    avg_days_variance,
    composite_score,
    performance_tier
FROM vw_supplier_ranking
ORDER BY supplier_rank;

-- Query 2: Edge-Case Audit — On-Time Yet Failed OTIF Due to Partial Shipments
SELECT
    supplier_id,
    supplier_name,
    COUNT(*) AS on_time_partial_lines,
    SUM(qty_ordered - qty_delivered) AS total_shortfall_units,
    ROUND(SUM((qty_ordered - qty_delivered) * (order_value / qty_ordered)), 2) AS shortfall_value
FROM vw_po_delivery_classified
WHERE sql_is_due_for_eval = 1
  AND sql_is_on_time = 1
  AND sql_is_partial = 1
GROUP BY supplier_id, supplier_name
ORDER BY on_time_partial_lines DESC;

-- Query 3: Early Delivery Congestion Analysis (>5 days early by Supplier & Warehouse)
SELECT
    supplier_name,
    warehouse_name,
    COUNT(*) AS total_early_lines,
    SUM(CASE WHEN sql_days_variance < -5 THEN 1 ELSE 0 END) AS extreme_early_gt5d,
    ROUND(AVG(sql_days_variance), 2) AS avg_early_days
FROM vw_po_delivery_classified
WHERE sql_is_due_for_eval = 1
  AND sql_is_early = 1
GROUP BY supplier_name, warehouse_name
ORDER BY extreme_early_gt5d DESC, total_early_lines DESC;

-- Query 4: Missing Delivery Date Audit (Overdue Unclosed vs Future Open In-Transit)
SELECT
    supplier_name,
    SUM(CASE WHEN sql_is_due_for_eval = 1 AND sql_is_missing_date = 1 THEN 1 ELSE 0 END) AS overdue_missing_lines,
    SUM(CASE WHEN sql_is_due_for_eval = 0 AND sql_is_missing_date = 1 THEN 1 ELSE 0 END) AS future_open_lines,
    ROUND(SUM(CASE WHEN sql_is_due_for_eval = 1 AND sql_is_missing_date = 1 THEN order_value ELSE 0 END), 2) AS overdue_at_risk_value
FROM vw_po_delivery_classified
GROUP BY supplier_name
ORDER BY overdue_missing_lines DESC;

-- Query 5: Rolling 3-Month OTIF Trend per Supplier (Window Function)
SELECT
    supplier_name,
    promised_year_month,
    due_lines,
    otif_rate_pct,
    ROUND(
        AVG(otif_rate_pct) OVER (
            PARTITION BY supplier_id
            ORDER BY promised_year_month
            ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
        ),
        2
    ) AS rolling_3m_otif_pct
FROM vw_supplier_monthly_trend
ORDER BY supplier_name, promised_year_month;

-- Query 6: Warehouse Drill-Down Scorecard
SELECT
    warehouse_id,
    warehouse_name,
    COUNT(*) AS due_lines,
    ROUND(SUM(sql_is_on_time) * 100.0 / COUNT(*), 2) AS on_time_rate_pct,
    ROUND(SUM(sql_is_otif) * 100.0 / COUNT(*), 2)    AS otif_rate_pct,
    ROUND(SUM(sql_is_early) * 100.0 / COUNT(*), 2)   AS early_rate_pct,
    ROUND(SUM(sql_is_partial) * 100.0 / COUNT(*), 2) AS partial_rate_pct
FROM vw_po_delivery_classified
WHERE sql_is_due_for_eval = 1
GROUP BY warehouse_id, warehouse_name
ORDER BY otif_rate_pct DESC;
