# Demo Video Script & Visual Walkthrough Guide

**Automated Visual Walkthrough:** [`reports/figures/dashboard_walkthrough.gif`](../reports/figures/dashboard_walkthrough.gif)  
**Interactive Live Dashboard to Record:** [`dashboard/index.html`](../dashboard/index.html) (or Power BI Desktop `.pbix` built via [`powerbi/POWERBI_BUILD_GUIDE.md`](../powerbi/POWERBI_BUILD_GUIDE.md))

---

## 2.5-Minute Narrated Screen Recording Script

### Scene 1 — Problem Statement & Star Schema (0:00 – 0:30)
- **Visual:** Show [`README.md`](../README.md) and [`docs/star_schema_diagram.png`](star_schema_diagram.png).
- **Narration:** *"Hi! Today I'm walking through Project #26: the Supplier Delivery Performance Dashboard. Our goal is to evaluate On-Time In-Full (OTIF) delivery performance and rank 5 strategic suppliers while cleanly handling real-world edge cases: early deliveries, missing delivery dates, and partial shipments. Our data warehouse follows a Star Schema centered on `FACT_PURCHASE_ORDERS` connected to `DIM_SUPPLIER`, `DIM_ITEM`, `DIM_WAREHOUSE`, and role-playing `DIM_DATE`."*

### Scene 2 — Python Data Cleaning & Verification (0:30 – 1:05)
- **Visual:** Run `python src/clean_and_score_po.py` and `python tests/test_kpi_and_sql_parity.py` in terminal, or scroll through [`notebooks/supplier_delivery_analysis.ipynb`](../notebooks/supplier_delivery_analysis.ipynb).
- **Narration:** *"Starting from 469 messy raw PO lines, our Python pipeline standardizes 93 inconsistent supplier names, parses 430 mixed-format dates, removes 15 duplicate extracts, and quarantines 4 invalid rows—leaving 450 cleaned lines and 435 due PO lines as of January 15, 2026 (with 15 future open orders cleanly excluded). Our unit and SQL parity tests verify 100% numeric agreement between Python and SQL."*

### Scene 3 — Oracle SQL Views & Scorecards (1:05 – 1:35)
- **Visual:** Open [`sql/oracle/03_views_supplier_scorecards.sql`](../sql/oracle/03_views_supplier_scorecards.sql) and [`sql/oracle/04_queries_analysis.sql`](../sql/oracle/04_queries_analysis.sql).
- **Narration:** *"In Oracle SQL, `VW_PO_DELIVERY_CLASSIFIED` recomputes every flag directly from raw dates and quantities, `VW_SUPPLIER_KPI_SCORECARD` aggregates OTIF and capped Fill Rate, and `VW_SUPPLIER_RANKING` applies our documented composite formula: 50% OTIF + 25% On-Time + 25% Fill Rate."*

### Scene 4 — Dashboard Walkthrough: Slicers, Ranking & Drill-Down (1:35 – 2:30)
- **Visual:** Open [`dashboard/index.html`](../dashboard/index.html) in a browser (or the Power BI `.pbix` report).
  1. Point to the top KPI cards: **71.03% OTIF**, **78.39% On-Time**, **85.75% In-Full**, **92.60% Fill Rate**.
  2. Point to the **5-Supplier Ranking Table**: Apex Industrial (#1, `94.30`), Nova Components (#2, `85.16`), Meridian Logistics (#3, `78.50`), Crestline Metals (#4, `73.22`), Zenith Hydraulics (#5, `60.48`).
  3. Click **Zenith Hydraulics Corp** row to filter/drill down across all charts—highlighting its 50.57% OTIF and 11.49% missing overdue dates.
  4. Click **Crestline Metals Co**—highlighting how 18.39% partial shipments drag OTIF down even when trucks arrive on time.
  5. Filter by **Warehouse** and **Delivery Status = ON_TIME_PARTIAL** to inspect individual PO lines in the exception explorer.
- **Narration:** *"Thanks for watching—all code, Oracle SQL scripts, Power BI DAX/M templates, tests, and reports are available in the repository."*
