# Data-Quality Report — Purchase Order Delivery Dataset

**Evaluation Reference Date:** `2026-01-15`  
**Pipeline Script:** [`src/clean_and_score_po.py`](../src/clean_and_score_po.py)  
**Machine-Readable Audit Output:** [`outputs/data_quality_metrics.json`](../outputs/data_quality_metrics.json)  
**Quarantined Records Log:** [`data/processed/quarantined_po_lines.csv`](../data/processed/quarantined_po_lines.csv)

---

## 1. Extract-to-Warehouse Reconciliation Summary

| Stage / Metric | Row Count | Share / Disposition |
|---|---:|---|
| **Raw ERP Purchase Order Extract** (`purchase_orders_raw.csv`) | **469** | Source input |
| Duplicate `po_line_id` extracts removed | -15 | Deduplicated (kept first valid extract) |
| Anomalous / invalid records quarantined | -4 | Excluded from KPIs; logged in `quarantined_po_lines.csv` |
| **Cleaned Star-Schema Fact Rows** (`fact_purchase_orders.csv`) | **450** | Loaded into star schema |
| Open future PO lines (`promised_date > 2026-01-15`, no delivery date) | 15 | Retained with `is_due_for_eval = 0` (`IN_TRANSIT_OPEN`), excluded from OTIF denominator |
| **Due PO Lines Evaluated for OTIF** | **435** | **87 due PO lines per supplier × 5 suppliers** |

---

## 2. Raw Data Anomalies Detected & Remediated

### 2.1 Supplier Name Formatting Inconsistencies (`93` rows standardized)
Raw PO extracts contained mixed casing, leading/trailing whitespace, and truncated suffixes (e.g., `" apex industrial ltd "`, `"APEX INDUSTRIAL LTD"`, `"Nova Components"`, `"ZENITH HYDRAULICS"`). All records were joined against canonical `supplier_id` master keys in [`dim_supplier.csv`](../data/processed/dim_supplier.csv) so group-by aggregations never split a supplier across multiple spelling variants.

### 2.2 Mixed Date Formats (`430` date strings standardized)
Raw dates arrived in four formats (`YYYY-MM-DD`, `DD/MM/YYYY`, `MM-DD-YYYY`, `DD-Mon-YYYY`), alongside `"N/A"` and `"TBD"` strings for missing delivery dates:
- `order_date`: **143** non-ISO strings reformatted to `YYYY-MM-DD`
- `promised_date`: **147** non-ISO strings reformatted to `YYYY-MM-DD`
- `actual_delivery_date`: **140** non-ISO strings reformatted to `YYYY-MM-DD` (missing/"N/A"/"TBD" normalized to `NULL`)

### 2.3 Duplicate Extract Rows (`15` rows removed)
Batch ERP exports re-emitted **15** duplicate `po_line_id` records (with uppercase `supplier_name_raw` casing). Deduplication on primary key `po_line_id` prevented double-counting in OTIF and order-value totals.

### 2.4 Quarantined Impossible Records (`4` rows isolated)
Four records violated physical/business integrity checks and were routed to [`quarantined_po_lines.csv`](../data/processed/quarantined_po_lines.csv):
- **2 rows** (`POL-99001`, `POL-99002`): `actual_delivery_date < order_date` (`ACTUAL_BEFORE_ORDER_DATE`)
- **2 rows** (`POL-99003`, `POL-99004`): `qty_delivered < 0` (`NEGATIVE_QTY_DELIVERED`) or `qty_ordered <= 0` (`NON_POSITIVE_QTY_ORDERED`)

---

## 3. Business Edge-Case Audit (Across 435 Due PO Lines)

| Edge Case | Count | % of Due Lines | KPI & Operational Treatment |
|---|---:|---:|---|
| **Early Deliveries (`days_variance < 0`)** | 106 | 24.37% | Counted as **On-Time** (`is_on_time = 1`); tracked separately via `Early Delivery Rate %`. |
| **Extreme Early Congestion (`days_variance < -5`)** | 15 | 3.45% | Flagged `EARLY_CONGESTION_RISK` (heavily concentrated in `SUP-003 Meridian Logistics Supply`). |
| **Missing Delivery Date (Past-Due)** | 21 | 4.83% | Flagged `MISSING_OVERDUE`; penalized as `is_on_time = 0`, `is_in_full = 0`, `is_otif = 0` (`qty_delivered = 0`). |
| **Open Future POs (`promised_date > 2026-01-15`)** | 15 | *(Excluded)* | Flagged `IN_TRANSIT_OPEN` (`is_due_for_eval = 0`) so active future orders do not distort historical OTIF. |
| **Partial Shipments (`qty_delivered < qty_ordered`)** | 41 | 9.43% | Flagged `is_partial = 1`, `is_in_full = 0`, `is_otif = 0`. |
| **On-Time Yet Partial Shipments** | 32 | 7.36% | **Critical distinction:** `is_on_time = 1` (arrived on/before promised date) but **failed OTIF** (`is_otif = 0`) due to quantity shortfall. |
| **Over-Deliveries (`qty_delivered > qty_ordered`)** | 7 | 1.61% | Flagged `SLIGHT_OVER_DELIVERY`; `capped_qty_delivered = LEAST(qty_delivered, qty_ordered)` prevents over-shipments from masking shortfalls in `Fill Rate %`. |
