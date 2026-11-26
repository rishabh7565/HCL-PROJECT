# Executive Insights Summary — Supplier Delivery Performance (FY 2025)

**Cut-off Evaluation Date:** `2026-01-15` | **Scope:** 435 due PO lines across 5 strategic suppliers ($7.67M total due order value)

---

## 1. Verified 5-Supplier Scorecard & Ranking

Composite Score Formula: $\text{Score} = 0.50 \times \text{OTIF \%} + 0.25 \times \text{On-Time \%} + 0.25 \times \text{Fill Rate \%}$

| Rank | Supplier | Due POs | On-Time % | In-Full % | **OTIF %** | Fill Rate % | Early % | Partial % | Missing % | Avg Var (d) | **Composite Score** | Tier |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **1** | **Apex Industrial Ltd** (`SUP-001`) | 87 | 93.10% | 98.85% | **93.10%** | 97.89% | 20.69% | 0.00% | 1.15% | +0.22 | **94.30** | Tier 1 - Strategic |
| **2** | **Nova Components Inc** (`SUP-002`) | 87 | 85.06% | 89.66% | **80.46%** | 94.67% | 24.14% | 4.60% | 5.75% | -0.20 | **85.16** | Tier 1 - Strategic |
| **3** | **Meridian Logistics Supply** (`SUP-003`) | 87 | 82.76% | 80.46% | **68.97%** | 93.31% | **45.98%** | 16.09% | 3.45% | -1.37 | **78.50** | Tier 2 - Preferred |
| **4** | **Crestline Metals Co** (`SUP-004`) | 87 | 75.86% | 79.31% | **62.07%** | 92.88% | 14.94% | **18.39%** | 2.30% | +1.33 | **73.22** | Tier 3 - Conditional |
| **5** | **Zenith Hydraulics Corp** (`SUP-005`) | 87 | 55.17% | 80.46% | **50.57%** | 85.60% | 16.09% | 8.05% | **11.49%** | +4.04 | **60.48** | Tier 4 - At-Risk |
| — | **Overall / Portfolio** | **435** | **78.39%** | **85.75%** | **71.03%** | **92.60%** | **24.37%** | **9.43%** | **4.83%** | **+0.73** | — | — |

---

## 2. Visual Summary

![Supplier Ranking Comparison](figures/supplier_ranking_comparison.png)

![Edge Case Breakdown](figures/edge_case_breakdown.png)

---

## 3. Key Analytical Findings

1. **Wide Reliability Dispersion Across the 5 Suppliers (93.10% vs. 50.57% OTIF):**
   - Only **2 of 5 suppliers** (`Apex Industrial Ltd` at **93.10% OTIF** and `Nova Components Inc` at **80.46% OTIF**) meet the 80% corporate OTIF target.
   - Portfolio-wide OTIF is **71.03%** (309 of 435 due PO lines), leaving **126 non-OTIF PO lines** driving downstream production delays and expedite risk.

2. **Spend Exposure Concentration in the Lowest-Ranked Supplier (`SUP-005 Zenith Hydraulics Corp`):**
   - `Zenith Hydraulics Corp` accounts for **$3,311,880.00** in due PO value (43.2% of total evaluated spend across the 5 suppliers), yet ranks **#5** with **50.57% OTIF**, **+4.04 days** average delay, and **11.49% missing/unclosed overdue delivery dates** (10 overdue PO lines with no recorded receipt).

3. **On-Time Metrics Alone Mask Partial-Shipment Failure (`7.36%` of all due POs):**
   - Across the portfolio, **32 out of 41 partial shipments** arrived on or before the promised date (`ON_TIME_PARTIAL` or `EARLY_PARTIAL`). Relying purely on On-Time % (78.39%) overstates true fulfillment readiness by **+7.36 percentage points** relative to OTIF (71.03%).
   - `Crestline Metals Co` (`SUP-004`) has the highest partial-shipment rate at **18.39%** (16 of 87 PO lines), explaining why its OTIF (62.07%) lags its On-Time Rate (75.86%) by 13.79 points.

4. **Early Delivery Dock Congestion (`SUP-003 Meridian Logistics Supply`):**
   - `Meridian Logistics Supply` delivers **45.98%** of its PO lines early (40 of 87 lines, average variance **-1.37 days**), including the bulk of extreme early deliveries (>5 days ahead of schedule). While early deliveries pass On-Time SLA, unscheduled early arrivals combined with a **16.09%** partial-shipment rate create receiving-dock congestion and split-receipt overhead.

---

## 4. Recommended Procurement & Operations Actions

| Priority | Target Supplier | Action Plan | Expected Impact |
|---|---|---|---|
| **P1 (Immediate)** | `SUP-005` Zenith Hydraulics Corp | Place under weekly expediting review; resolve the **10 overdue missing-date POs**; initiate secondary-supplier qualification for high-value valves & actuators. | Reduces >\$459K undelivered/at-risk spend gap and lifts portfolio OTIF. |
| **P2 (30 Days)** | `SUP-004` Crestline Metals Co | Issue a formal Corrective Action Plan (CAP) targeting **18.39% partial shipments**; require pre-shipment short-pick notifications 48 hours before dispatch. | Closes the 13.79-pt gap between On-Time % and OTIF %. |
| **P3 (60 Days)** | `SUP-003` Meridian Logistics Supply | Enforce an **Early Delivery Tolerance Window (-2 to 0 days)** in PO terms and consolidate split-lot shipments to eliminate dock congestion. | Cuts unscheduled early receiving spikes and partial-receipt processing. |
| **P4 (Strategic)** | `SUP-001` Apex & `SUP-002` Nova | Reward Tier 1 performance (`94.30` and `85.16` scores) with preferred volume allocation and automated EDI receipt confirmation. | Locks in high-reliability supply base. |
