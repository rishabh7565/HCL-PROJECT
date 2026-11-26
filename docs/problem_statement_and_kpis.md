# Problem Statement & KPI Definitions

## 1. Business Problem Statement

A mid-sized manufacturing and distribution organization procures direct materials, sub-assemblies, and packaging supplies from **5 strategic suppliers** across **3 regional warehouses** (`WH-NORTH`, `WH-SOUTH`, `WH-WEST`). Over the past fiscal year (`FY 2025`, evaluated as of cut-off date `2026-01-15`), operations and supply chain teams experienced recurring stockouts, unplanned expedite costs, and receiving-dock congestion caused by:

1. **Late and unconfirmed deliveries** (including purchase order lines whose promised delivery date has passed with no recorded delivery date).
2. **Partial shipments** where suppliers deliver less than the ordered quantity, creating backorders and line-stop risks even when the truck arrives on time.
3. **Uncontrolled early deliveries** arriving well ahead of schedule, inflating safety-stock carrying costs and straining warehouse receiving capacity.
4. **Fragmented ERP/PO exports** containing inconsistent date formats, duplicate PO line extracts, unstandardized supplier naming, and invalid date/quantity entries.

**Objective:** Build an end-to-end **Supplier Delivery Performance Dashboard** pipeline using **Python** (data cleaning, anomaly detection, and OTIF verification), **Oracle SQL** (star-schema warehouse DDL, ETL load scripts, analytical views, and supplier scorecards), and **Power BI** (interactive ranking dashboard with slicers and drill-down) to accurately measure **On-Time In-Full (OTIF)** performance and rank all 5 suppliers using a transparent, reproducible scoring model.

---

## 2. Edge-Case Business Rules

All three pipeline layers (**Python**, **Oracle SQL**, and **Power BI DAX**) enforce the exact same deterministic rules using a fixed evaluation cut-off date `REFERENCE_DATE = 2026-01-15`:

| Edge Case | Definition | Treatment in KPIs |
|---|---|---|
| **Future Open PO Lines** | `actual_delivery_date IS NULL` AND `promised_date > 2026-01-15` | Classified as `IN_TRANSIT_OPEN`. **Excluded** from closed/due OTIF denominator so open future orders do not artificially penalize suppliers. |
| **Missing Delivery Date (Past-Due)** | `actual_delivery_date IS NULL` AND `promised_date <= 2026-01-15` | Classified as `MISSING_OVERDUE`. **Included** in due PO denominator as `is_on_time = 0`, `is_in_full = 0`, `is_otif = 0` (`qty_delivered` treated as `0` for due fill rate unless partial receipt logged). |
| **Early Deliveries** | `actual_delivery_date < promised_date` (`days_variance < 0`) | Counted as **On-Time** (`is_on_time = 1`) for OTIF compliance, AND tracked separately via `is_early = 1` and `Early Delivery Rate %`. Deliveries > 5 days early (`days_variance < -5`) are flagged as `EARLY_CONGESTION_RISK`. |
| **On-Schedule Deliveries** | `actual_delivery_date = promised_date` (`days_variance = 0`) | Counted as `is_on_time = 1`, `is_early = 0`. |
| **Late Deliveries** | `actual_delivery_date > promised_date` (`days_variance > 0`) | Counted as `is_on_time = 0`, `is_otif = 0`. |
| **Partial Shipments** | `actual_delivery_date IS NOT NULL` AND `0 < qty_delivered < qty_ordered` | Flagged as `is_partial = 1`, `is_in_full = 0`, `is_otif = 0` (even if `is_on_time = 1`). Shortfall quantity (`qty_ordered - qty_delivered`) reduces `Fill Rate %`. |
| **Zero-Quantity Delivered Line** | `actual_delivery_date IS NOT NULL` AND `qty_delivered = 0` | Flagged as `is_partial = 1`, `is_in_full = 0`, `is_otif = 0`. |
| **Over-Deliveries** | `qty_delivered > qty_ordered` | Treated as `is_in_full = 1` (`qty_delivered >= qty_ordered`); flagged in data quality audit if >110% of ordered qty; Fill Rate caps line contribution at `100%` (or reports raw vs capped fill rate; here Fill Rate uses `SUM(LEAST(qty_delivered, qty_ordered)) / SUM(qty_ordered)` so over-delivery on one PO cannot mask a shortfall on another!). |

---

## 3. KPI Definitions & Mathematical Formulas

Let $N_{\text{due}}$ be the count of **due/evaluable PO lines** (all valid cleaned PO lines where `promised_date <= 2026-01-15`).

1. **Delivery Variance (Days)**:
   $$\text{Days Variance} = \text{actual\_delivery\_date} - \text{promised\_date}$$
   *(Negative = early, 0 = exact promised date, Positive = late; NULL for missing dates.)*

2. **On-Time Rate (%)**:
   $$\text{On-Time Rate} = \frac{\sum_{i \in N_{\text{due}}} \mathbb{I}(\text{is\_on\_time}_i = 1)}{N_{\text{due}}} \times 100$$
   where $\text{is\_on\_time}_i = 1$ iff `actual_delivery_date IS NOT NULL` and `actual_delivery_date <= promised_date`.

3. **In-Full Rate (%)**:
   $$\text{In-Full Rate} = \frac{\sum_{i \in N_{\text{due}}} \mathbb{I}(\text{is\_in\_full}_i = 1)}{N_{\text{due}}} \times 100$$
   where $\text{is\_in\_full}_i = 1$ iff `actual_delivery_date IS NOT NULL` and `qty_delivered >= qty_ordered`.

4. **OTIF Rate — On-Time In-Full (%)** *(Primary Reliability KPI)*:
   $$\text{OTIF Rate} = \frac{\sum_{i \in N_{\text{due}}} \mathbb{I}(\text{is\_on\_time}_i = 1 \;\land\; \text{is\_in\_full}_i = 1)}{N_{\text{due}}} \times 100$$

5. **Quantity Fill Rate (%)** *(Capped per line to prevent over-shipment masking)*:
   $$\text{Fill Rate} = \frac{\sum_{i \in N_{\text{due}}} \min(\text{qty\_delivered}_i,\; \text{qty\_ordered}_i)}{\sum_{i \in N_{\text{due}}} \text{qty\_ordered}_i} \times 100$$

6. **Early Delivery Rate (%)**:
   $$\text{Early Delivery Rate} = \frac{\sum_{i \in N_{\text{due}}} \mathbb{I}(\text{days\_variance}_i < 0)}{N_{\text{due}}} \times 100$$

7. **Partial Shipment Rate (%)**:
   $$\text{Partial Shipment Rate} = \frac{\sum_{i \in N_{\text{due}}} \mathbb{I}(\text{actual\_delivery\_date}_i \text{ IS NOT NULL} \;\land\; \text{qty\_delivered}_i < \text{qty\_ordered}_i)}{N_{\text{due}}} \times 100$$

8. **Missing Delivery Date Rate (%)**:
   $$\text{Missing Date Rate} = \frac{\sum_{i \in N_{\text{due}}} \mathbb{I}(\text{actual\_delivery\_date}_i \text{ IS NULL})}{N_{\text{due}}} \times 100$$

9. **Average Delivery Variance (Days)** *(among delivered due PO lines)*:
   $$\text{Avg Days Variance} = \frac{1}{N_{\text{delivered}}} \sum_{i \in N_{\text{delivered}}} (\text{actual\_delivery\_date}_i - \text{promised\_date}_i)$$

---

## 4. Supplier Ranking Score Definition

Suppliers are ranked from **1 (Best)** to **5 (Lowest)** using a deterministic **Composite Supplier Performance Score (0–100 scale)**:

$$\text{Composite Score} = 0.50 \times \text{OTIF Rate (\%)} + 0.25 \times \text{On-Time Rate (\%)} + 0.25 \times \text{Fill Rate (\%)}$$

### Rationale for Weights
- **50% OTIF Rate**: Rewards simultaneous schedule and quantity adherence (core customer-service & production-continuity metric).
- **25% On-Time Rate**: Credits schedule reliability even when minor partial quantity shortfalls occur.
- **25% Fill Rate**: Measures total volume fulfillment and penalizes severe under-deliveries and unclosed missing-date POs.

### Performance Tier Classification
| Composite Score | Tier | Procurement Action |
|---|---|---|
| $\ge 85.0$ | **Tier 1 — Strategic Partner** | Eligible for volume expansion & multi-year contracts |
| $75.0 - 84.99$ | **Tier 2 — Preferred** | Maintain allocation; monitor quarterly variance |
| $65.0 - 74.99$ | **Tier 3 — Conditional** | Corrective Action Plan (CAP) required on late/partial lines |
| $< 65.0$ | **Tier 4 — At-Risk** | Dual-source immediately; executive supplier review |

*Tie-breaking rule:* If two suppliers have identical `Composite Score` (rounded to 2 decimals), rank by higher `OTIF Rate (%)`, then higher `Fill Rate (%)`, then lower `Avg Days Variance`.
