# Software Requirements Specification (SRS)
## Project #26: Supplier Delivery Performance Dashboard

| Metadata Field | Value |
|---|---|
| **Project ID & Title** | #26 — Supplier Delivery Performance Dashboard |
| **Domain** | Operations, IT and Supply Chain |
| **Submission Format** | HCL Tech Project Submission |
| **GitHub Repository** | `https://github.com/<your-github-username>/supplier-delivery-performance-dashboard` *(Update handle after `git push`)* |
| **Evaluation Cut-off Date** | `2026-01-15` (FY 2025 Purchase Order Dataset) |
| **Primary Stack** | Python 3.14 (Pandas, NumPy, Matplotlib), Oracle SQL (DDL, Load, Views, Queries), Power BI (DAX, Power Query M) + Interactive HTML Mirror |

---

## 1. Introduction & Project Scope (Excel Specification Matrix)

This SRS formally captures all functional, analytical, and deliverable requirements specified for **Project #26**:

| Specification Dimension | Requirement Details |
|---|---|
| **Core Capabilities** | Python on-time calculation; SQL supplier scorecards; Power BI supplier ranking |
| **Dataset & Verification** | Purchase order dataset; verify on-time and OTIF rate for **5 suppliers** |
| **Mandatory Edge Cases** | **Early deliveries**, **missing delivery dates**, **partial shipments** |
| **Acceptance Criteria** | On-time-in-full (OTIF) rate per supplier verified correct; supplier ranking with composite score definition documented |
| **Required Deliverables** | 1. Problem statement and KPI definitions<br>2. ER or star-schema diagram<br>3. Python cleaning script and Jupyter notebook (`.ipynb`)<br>4. Oracle SQL scripts (`DDL`, `load`, `queries`, `views`)<br>5. Power BI dashboard (`.pbix` build assets, DAX, M, slicers & drill-down + interactive HTML mirror)<br>6. Data-quality report<br>7. Insights summary<br>8. `README.md`<br>9. GitHub repository<br>10. Demo video walkthrough & script |

---

## 2. Business Problem Statement & KPI Definitions

Procurement and warehouse operations require an auditable analytical pipeline to evaluate delivery reliability across **5 strategic suppliers** (`SUP-001` through `SUP-005`) across **3 regional warehouses** (`WH-NORTH`, `WH-SOUTH`, `WH-WEST`).

### 2.1 KPI Mathematical Definitions (Evaluated over Due PO Lines $N_{\text{due}}$ where `promised_date <= 2026-01-15`)
- **Days Variance**: $\text{actual\_delivery\_date} - \text{promised\_date}$ (negative = early, 0 = exact, positive = late).
- **On-Time Rate (%)**: $\frac{\sum \mathbb{I}(\text{actual\_delivery\_date} \le \text{promised\_date})}{N_{\text{due}}} \times 100$
- **In-Full Rate (%)**: $\frac{\sum \mathbb{I}(\text{qty\_delivered} \ge \text{qty\_ordered})}{N_{\text{due}}} \times 100$
- **OTIF Rate (%)**: $\frac{\sum \mathbb{I}(\text{is\_on\_time} = 1 \land \text{is\_in\_full} = 1)}{N_{\text{due}}} \times 100$
- **Fill Rate (%)**: $\frac{\sum \min(\text{qty\_delivered}, \text{qty\_ordered})}{\sum \text{qty\_ordered}} \times 100$ *(capped per PO line)*
- **Early Delivery Rate (%)**: $\frac{\sum \mathbb{I}(\text{days\_variance} < 0)}{N_{\text{due}}} \times 100$
- **Partial Shipment Rate (%)**: $\frac{\sum \mathbb{I}(\text{actual\_delivery\_date IS NOT NULL} \land \text{qty\_delivered} < \text{qty\_ordered})}{N_{\text{due}}} \times 100$
- **Missing Delivery Date Rate (%)**: $\frac{\sum \mathbb{I}(\text{actual\_delivery\_date IS NULL})}{N_{\text{due}}} \times 100$

### 2.2 Documented Supplier Ranking Score Formula
$$\text{Composite Score} = 0.50 \times \text{OTIF Rate (\%)} + 0.25 \times \text{On-Time Rate (\%)} + 0.25 \times \text{Fill Rate (\%)}$$
- **Tiers**: `>= 85.0` **Tier 1 - Strategic** | `75.0 - 84.99` **Tier 2 - Preferred** | `65.0 - 74.99` **Tier 3 - Conditional** | `< 65.0` **Tier 4 - At-Risk**

---

## 3. Functional Requirements

| ID | Requirement Description | Implementation Artifact |
|---|---|---|
| **FR-01** | Ingest messy raw PO CSV exports, standardize supplier names (`93` fixes), parse 4 date formats (`430` fixes), deduplicate `po_line_id` (`15` removed), and quarantine invalid records (`4` isolated). | `src/clean_and_score_po.py`, `notebooks/supplier_delivery_analysis.ipynb` |
| **FR-02** | Classify early deliveries (`days_variance < 0`) as On-Time while flagging >5 days early as `EARLY_CONGESTION_RISK`. | `classify_po_line()`, `VW_PO_DELIVERY_CLASSIFIED` |
| **FR-03** | Separate missing delivery dates into `MISSING_OVERDUE` (`promised_date <= 2026-01-15`, penalized in OTIF) vs. `IN_TRANSIT_OPEN` (`promised_date > 2026-01-15`, excluded from OTIF denominator). | `classify_po_line()`, `VW_PO_DELIVERY_CLASSIFIED` |
| **FR-04** | Flag partial shipments (`qty_delivered < qty_ordered`) as `is_in_full = 0` and `is_otif = 0` even when arriving on time. | `classify_po_line()`, `DAX_Measures.dax` |
| **FR-05** | Persist cleaned data in an Oracle Star Schema (`FACT_PURCHASE_ORDERS`, `DIM_SUPPLIER`, `DIM_ITEM`, `DIM_WAREHOUSE`, `DIM_DATE`) with PK/FK/CHECK constraints and analytical scorecard views. | `sql/oracle/01_ddl_star_schema.sql` through `04_queries_analysis.sql` |
| **FR-06** | Provide an interactive supplier ranking dashboard with slicers (Supplier, Warehouse, Category, Quarter/Month, Delivery Status) and drill-down views. | `powerbi/*`, `dashboard/index.html` |
| **FR-07** | Guarantee 100% numeric parity between Python KPIs and SQL scorecard views across all 5 suppliers via automated unit tests. | `tests/test_kpi_and_sql_parity.py` |

---

## 4. Non-Functional Requirements

- **NFR-01 Accuracy & Auditability**: All KPIs across Python, Oracle SQL, and Power BI DAX must match to 2 decimal places (`0.01%`).
- **NFR-02 Reproducibility**: Dataset generation uses deterministic `SEED = 42` and explicit `REFERENCE_DATE = 2026-01-15`.
- **NFR-03 Data Integrity**: Referential integrity enforced via Oracle foreign keys and non-negative quantity `CHECK` constraints.
- **NFR-04 Traceability**: Every quarantined record and non-OTIF exception line is persisted for procurement audit.

---

## 5. System & Star Schema Architecture

The star schema separates transactional PO line facts from conformed master dimensions (`DIM_SUPPLIER`, `DIM_ITEM`, `DIM_WAREHOUSE`, role-playing `DIM_DATE`). See [`docs/star_schema_diagram.md`](star_schema_diagram.md) and [`docs/star_schema_diagram.png`](star_schema_diagram.png).

---

## 6. Verified Acceptance Results (5 Suppliers)

| Rank | Supplier ID | Supplier Name | Due POs | On-Time % | In-Full % | OTIF % | Fill Rate % | Composite Score | Tier |
|---:|---|---|---:|---:|---:|---:|---:|---:|---|
| 1 | `SUP-001` | Apex Industrial Ltd | 87 | 93.10% | 98.85% | 93.10% | 97.89% | **94.30** | Tier 1 - Strategic |
| 2 | `SUP-002` | Nova Components Inc | 87 | 85.06% | 89.66% | 80.46% | 94.67% | **85.16** | Tier 1 - Strategic |
| 3 | `SUP-003` | Meridian Logistics Supply | 87 | 82.76% | 80.46% | 68.97% | 93.31% | **78.50** | Tier 2 - Preferred |
| 4 | `SUP-004` | Crestline Metals Co | 87 | 75.86% | 79.31% | 62.07% | 92.88% | **73.22** | Tier 3 - Conditional |
| 5 | `SUP-005` | Zenith Hydraulics Corp | 87 | 55.17% | 80.46% | 50.57% | 85.60% | **60.48** | Tier 4 - At-Risk |

---

## 7. Deliverable Traceability Matrix

| Deliverable | Repository Path |
|---|---|
| Problem Statement & KPI Definitions | [`docs/problem_statement_and_kpis.md`](problem_statement_and_kpis.md) |
| Star Schema Diagram | [`docs/star_schema_diagram.md`](star_schema_diagram.md), [`docs/star_schema_diagram.png`](star_schema_diagram.png) |
| Python Cleaning Script & Notebook | [`src/clean_and_score_po.py`](../src/clean_and_score_po.py), [`notebooks/supplier_delivery_analysis.ipynb`](../notebooks/supplier_delivery_analysis.ipynb) |
| Oracle SQL Scripts (DDL, Load, Views, Queries) | [`sql/oracle/`](../sql/oracle/) |
| Power BI Dashboard Assets & Interactive Mirror | [`powerbi/`](../powerbi/), [`dashboard/index.html`](../dashboard/index.html) |
| Data-Quality Report | [`reports/data_quality_report.md`](../reports/data_quality_report.md) |
| Insights Summary | [`reports/insights_summary.md`](../reports/insights_summary.md) |
| PowerPoint Presentation | [`presentation/Supplier_Delivery_Performance_Presentation.pptx`](../presentation/Supplier_Delivery_Performance_Presentation.pptx) |
| Demo Video Walkthrough & Script | [`reports/figures/dashboard_walkthrough.gif`](../reports/figures/dashboard_walkthrough.gif), [`docs/demo_video_script.md`](demo_video_script.md) |
| README & GitHub Repository | [`README.md`](../README.md) — `https://github.com/<your-github-username>/supplier-delivery-performance-dashboard` |
