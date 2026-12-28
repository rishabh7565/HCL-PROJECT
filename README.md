# Supplier Delivery Performance Dashboard (Project #26)

[![Automated checks](https://github.com/rishabh7565/HCL-PROJECT/actions/workflows/scorecard.yml/badge.svg?branch=main)](https://github.com/rishabh7565/HCL-PROJECT/actions/workflows/scorecard.yml) · [Contribute](CONTRIBUTING.md) · [Open the interactive scorecard](https://rishabh7565.github.io/suppliers/)

An end-to-end **Operations, IT & Supply Chain** analytics project measuring supplier **On-Time In-Full (OTIF)** reliability, diagnosing delivery edge cases (**early deliveries**, **missing delivery dates**, **partial shipments**), and ranking **5 strategic suppliers** across **Python**, **Oracle SQL**, and **Power BI**.

## Delivery walkthrough

[<img src="docs/demo/preview.jpg" width="600" alt="Compare partial and full deliveries, filter by supplier and reset the dashboard">](https://raw.githubusercontent.com/rishabh7565/HCL-PROJECT/main/docs/demo/walkthrough.mp4)

**[▶ Watch the 17-second demo](https://raw.githubusercontent.com/rishabh7565/HCL-PROJECT/main/docs/demo/walkthrough.mp4)** · [Changelog](CHANGELOG.md)

Compare partial and full deliveries, filter by supplier and reset the dashboard. The recording uses sample data.

---

## Verified 5-Supplier Scorecard Summary

**Evaluation Reference Date:** `2026-01-15` | **Composite Score Formula:** `0.50 × OTIF % + 0.25 × On-Time % + 0.25 × Fill Rate %`

| Rank | Supplier | Due POs | On-Time % | In-Full % | OTIF % | Fill Rate % | Early % | Partial % | Missing % | Composite Score | Tier |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | **Apex Industrial Ltd** | 87 | 93.10% | 98.85% | **93.10%** | 97.89% | 20.69% | 0.00% | 1.15% | **94.30** | Tier 1 - Strategic |
| 2 | **Nova Components Inc** | 87 | 85.06% | 89.66% | **80.46%** | 94.67% | 24.14% | 4.60% | 5.75% | **85.16** | Tier 1 - Strategic |
| 3 | **Meridian Logistics Supply** | 87 | 82.76% | 80.46% | **68.97%** | 93.31% | 45.98% | 16.09% | 3.45% | **78.50** | Tier 2 - Preferred |
| 4 | **Crestline Metals Co** | 87 | 75.86% | 79.31% | **62.07%** | 92.88% | 14.94% | 18.39% | 2.30% | **73.22** | Tier 3 - Conditional |
| 5 | **Zenith Hydraulics Corp** | 87 | 55.17% | 80.46% | **50.57%** | 85.60% | 16.09% | 8.05% | 11.49% | **60.48** | Tier 4 - At-Risk |

---

## Architecture & Star Schema

![Star Schema Diagram](docs/star_schema_diagram.png)

- **Fact Table:** `FACT_PURCHASE_ORDERS` (450 cleaned PO lines; 435 due lines evaluated, 15 open future orders excluded)
- **Dimensions:** `DIM_SUPPLIER` (5 suppliers), `DIM_ITEM` (10 SKUs across 5 categories), `DIM_WAREHOUSE` (3 hubs), `DIM_DATE` (role-playing order, promised, and actual dates)

---

## Repository Structure

```text
supplier-delivery-performance-dashboard/
├── dashboard/
│   └── index.html                         # Interactive HTML/Plotly dashboard with slicers & drill-down
├── data/
│   ├── raw/                               # Raw messy PO extract + master CSVs
│   └── processed/                         # Cleaned star-schema CSVs + quarantined_po_lines.csv
├── docs/
│   ├── problem_statement_and_kpis.md      # Problem statement, edge-case rules, KPI & score definitions
│   ├── star_schema_diagram.md             # Mermaid ER diagram & star-schema specification
│   ├── star_schema_diagram.png            # Visual star-schema diagram
│   └── demo_video_script.md               # 2.5-minute screen-demo narration script
├── notebooks/
│   └── supplier_delivery_analysis.ipynb   # Executed Jupyter verification & visualization notebook
├── outputs/
│   ├── supplier_scorecard_python.csv      # Verified 5-supplier scorecard
│   ├── monthly_trend_python.csv           # Monthly OTIF trend per supplier
│   ├── exception_orders_python.csv        # Non-OTIF & early delivery exception register
│   └── data_quality_metrics.json          # Pipeline audit counts
├── powerbi/
│   ├── DAX_Measures.dax                   # Complete DAX measure definitions
│   ├── PowerQuery_M_Transformations.pq    # Power Query M star-schema ingestion scripts
│   ├── SupplierTheme.json                 # Power BI report theme JSON
│   └── POWERBI_BUILD_GUIDE.md             # Step-by-step .pbix build guide (slicers & drill-down)
├── reports/
│   ├── data_quality_report.md             # Detailed cleaning & edge-case audit report
│   ├── insights_summary.md                # Executive findings & procurement action plan
│   └── figures/                           # PNG charts + dashboard_walkthrough.gif
├── sql/oracle/
│   ├── 01_ddl_star_schema.sql             # Oracle DDL (tables, PK/FK/CHECK constraints, indexes)
│   ├── 02_load_data.sql                   # Oracle dimension seed & CONNECT BY date generator
│   ├── 02b_fact_purchase_orders.ctl       # Oracle SQL*Loader control file
│   ├── 02c_insert_fact_purchase_orders.sql# Pure-SQL Oracle INSERT statements (450 rows)
│   ├── 03_views_supplier_scorecards.sql   # Analytical scorecard, ranking & exception views
│   └── 04_queries_analysis.sql            # 6 verification & edge-case Oracle queries
├── src/
│   ├── generate_dataset.py                # Deterministic messy PO dataset generator
│   ├── clean_and_score_po.py              # Cleaning, star-schema builder & OTIF scorecard engine
│   ├── generate_oracle_inserts.py         # Oracle INSERT script generator
│   ├── render_star_schema.py              # Star-schema diagram renderer
│   ├── build_notebook_and_charts.py       # Notebook builder, charts & walkthrough GIF generator
│   └── build_interactive_dashboard.py     # Self-contained interactive HTML dashboard builder
└── tests/
    └── test_kpi_and_sql_parity.py         # Edge-case unit tests & Python<->SQL parity suite
```

---

## How to Reproduce

1. **Generate raw data, clean into star schema, and compute Python scorecard:**
   ```powershell
   python src/generate_dataset.py
   python src/clean_and_score_po.py
   ```
2. **Run edge-case unit tests and Python ↔ SQL parity verification:**
   ```powershell
   python tests/test_kpi_and_sql_parity.py
   ```
3. **Run the Oracle SQL scripts** (in SQL*Plus / SQLcl / Oracle Live SQL):
   - Execute `sql/oracle/01_ddl_star_schema.sql`
   - Execute `sql/oracle/02_load_data.sql` and `sql/oracle/02c_insert_fact_purchase_orders.sql` (or load via `sqlldr control=sql/oracle/02b_fact_purchase_orders.ctl`)
   - Execute `sql/oracle/03_views_supplier_scorecards.sql` and `sql/oracle/04_queries_analysis.sql`
4. **Open the Interactive Dashboard or Build the `.pbix` File:**
   - Open `dashboard/index.html` in any browser to test slicers, supplier drill-down, and PO exception filtering immediately.
   - Follow `powerbi/POWERBI_BUILD_GUIDE.md` in **Power BI Desktop** using `powerbi/PowerQuery_M_Transformations.pq` and `powerbi/DAX_Measures.dax` to save `SupplierDeliveryPerformance.pbix`.

## How the data moves

```mermaid
flowchart TD
  A[Purchase order lines] --> B[Python cleaning]
  B --> C[Processed facts and dimensions]
  C --> D[HTML and Plotly]
  C --> E[Power BI]
  C --> F[SQL score checks]
```

The portfolio hosts a static snapshot. Rebuild the report when the source data changes.

## Automated checks

Open the [latest workflow](https://github.com/rishabh7565/HCL-PROJECT/actions/workflows/scorecard.yml) and expand the test steps for coverage summaries. Coverage measures the code exercised by the tests. It does not guarantee correctness. Dependabot checks dependencies weekly. Review changes before merging.
