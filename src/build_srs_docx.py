"""Generate a formatted Microsoft Word (.docx) SRS document for HCL Tech submission."""

from __future__ import annotations

from pathlib import Path
import pandas as pd
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH


def add_styled_table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Light Grid Accent 1"
    hdr_cells = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr_cells[i].text = h
        for p in hdr_cells[i].paragraphs:
            for r in p.runs:
                r.bold = True
                r.font.size = Pt(9)
    for row in rows:
        cells = table.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = str(val)
            for p in cells[i].paragraphs:
                for r in p.runs:
                    r.font.size = Pt(8.5)


def build_srs_docx(project_root: Path, github_url: str = "https://github.com/<your-github-username>/supplier-delivery-performance-dashboard") -> Path:
    sc = pd.read_csv(project_root / "outputs" / "supplier_scorecard_python.csv")
    doc = Document()

    # Title
    title = doc.add_heading("Software Requirements Specification (SRS)", level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub = doc.add_paragraph("Project #26: Supplier Delivery Performance Dashboard (HCL Tech Submission)")
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub.runs[0].bold = True
    sub.runs[0].font.color.rgb = RGBColor(15, 76, 129)

    add_styled_table(
        doc,
        ["Document Attribute", "Details"],
        [
            ["Project ID & Name", "#26 — Supplier Delivery Performance Dashboard"],
            ["Domain", "Operations, IT and Supply Chain"],
            ["GitHub Repository Link", github_url],
            ["Evaluation Reference Date", "2026-01-15 (FY 2025 PO Dataset, 469 Raw -> 450 Clean -> 435 Due Lines)"],
            ["Technology Stack", "Python 3.14 (Pandas, Matplotlib), Oracle SQL, Power BI (DAX & Power Query M), Interactive HTML"],
        ],
    )

    doc.add_heading("1. Project Scope & Excel Specification Matrix", level=1)
    doc.add_paragraph(
        "This SRS incorporates every requirement from the Project #26 specification matrix:"
    )
    add_styled_table(
        doc,
        ["Specification Area", "Required Scope"],
        [
            ["Core Implementation", "Python on-time calculation; SQL supplier scorecards; Power BI supplier ranking"],
            ["Dataset & Verification", "Purchase order dataset; verify on-time & OTIF rates across 5 suppliers"],
            ["Edge Cases Handled", "Early deliveries, missing delivery dates (overdue vs. future open), partial shipments"],
            ["Acceptance Criteria", "OTIF rate per supplier verified correct; supplier ranking with documented score definition"],
            ["Required Deliverables", "Problem statement & KPI definitions; ER/star-schema diagram; Python cleaning script & IPYNB notebook; Oracle SQL scripts (DDL, load, queries, views); Power BI dashboard (.pbix assets with slicers & drill-down); Data-quality report; Insights summary; README; PowerPoint presentation; GitHub repository; Demo video"],
        ],
    )

    doc.add_heading("2. Problem Statement & KPI Definitions", level=1)
    doc.add_paragraph(
        "Operations and supply chain teams face stockouts, backorders, and dock congestion due to late deliveries, "
        "unclosed overdue purchase orders, partial shipments, and unscheduled early deliveries. All pipeline layers "
        "(Python, Oracle SQL, and Power BI DAX) evaluate due PO lines (promised_date <= 2026-01-15) using identical rules:"
    )
    kpis = [
        "On-Time Rate (%) = (Lines with actual_delivery_date <= promised_date) / Due PO Lines * 100 (includes early deliveries).",
        "In-Full Rate (%) = (Lines with qty_delivered >= qty_ordered) / Due PO Lines * 100.",
        "OTIF Rate (%) = (Lines both On-Time AND In-Full) / Due PO Lines * 100.",
        "Fill Rate (%) = SUM(MIN(qty_delivered, qty_ordered)) / SUM(qty_ordered) * 100 (capped per line).",
        "Early Delivery Rate (%), Partial Shipment Rate (%), Missing Delivery Date Rate (%), Avg Days Variance.",
        "Composite Score (0-100) = 0.50 * OTIF Rate % + 0.25 * On-Time Rate % + 0.25 * Fill Rate %.",
    ]
    for k in kpis:
        doc.add_paragraph(k, style="List Bullet")

    doc.add_heading("3. Functional & Non-Functional Requirements", level=1)
    add_styled_table(
        doc,
        ["Req ID", "Requirement Description", "Verification Method"],
        [
            ["FR-01", "Clean raw PO extracts: standardize supplier names (93 fixes), parse 4 date formats (430 fixes), deduplicate po_line_id (15 removed), quarantine invalid dates/qtys (4 rows).", "Data Quality JSON & Report"],
            ["FR-02", "Classify early deliveries as On-Time while flagging >5 days early as EARLY_CONGESTION_RISK.", "Unit Test + SQL View"],
            ["FR-03", "Penalize past-due missing delivery dates as NOT OTIF; exclude future open POs (promised_date > 2026-01-15).", "Unit Test + SQL View"],
            ["FR-04", "Flag partial shipments as In-Full = 0 and OTIF = 0 even if delivered on or before promised date.", "Unit Test + SQL View"],
            ["FR-05", "Implement Oracle Star Schema DDL, SQL*Loader / INSERT loads, analytical views, and 6 verification queries.", "Oracle SQL Scripts + SQLite Parity Test"],
            ["FR-06", "Provide Power BI DAX measures, Power Query M scripts, theme, slicers, drill-down guide, and live interactive dashboard.", "powerbi/* & dashboard/index.html"],
            ["NFR-01", "100% numeric parity between Python KPI output and SQL scorecard output across all 5 suppliers.", "tests/test_kpi_and_sql_parity.py (5/5 OK)"],
        ],
    )

    doc.add_heading("4. Star Schema Architecture", level=1)
    doc.add_paragraph(
        "Center Fact Table: FACT_PURCHASE_ORDERS (450 rows, grain: 1 PO line) joined to DIM_SUPPLIER (5 rows), "
        "DIM_ITEM (10 rows), DIM_WAREHOUSE (3 rows), and role-playing DIM_DATE."
    )
    schema_img = project_root / "docs" / "star_schema_diagram.png"
    if schema_img.exists():
        doc.add_picture(str(schema_img), width=Inches(6.2))

    doc.add_heading("5. Verified 5-Supplier Scorecard Results", level=1)
    sc_rows = []
    for _, r in sc.iterrows():
        sc_rows.append([
            str(int(r["supplier_rank"])),
            r["supplier_name"],
            str(int(r["total_due_po_lines"])),
            f"{r['on_time_rate_pct']:.2f}%",
            f"{r['in_full_rate_pct']:.2f}%",
            f"{r['otif_rate_pct']:.2f}%",
            f"{r['fill_rate_pct']:.2f}%",
            f"{r['composite_score']:.2f}",
            r["performance_tier"],
        ])
    add_styled_table(
        doc,
        ["Rank", "Supplier", "Due POs", "On-Time %", "In-Full %", "OTIF %", "Fill Rate %", "Score", "Tier"],
        sc_rows,
    )

    doc.add_heading("6. GitHub Repository & Submission Traceability", level=1)
    doc.add_paragraph(f"GitHub Repository URL: {github_url}")
    doc.add_paragraph(
        "All source code, IPYNB notebook, Oracle SQL scripts, Power BI templates, PowerPoint deck, "
        "data-quality report, insights summary, and walkthrough demo assets are tracked in the repository."
    )

    out_docx = project_root / "docs" / "SRS_Supplier_Delivery_Performance.docx"
    doc.save(out_docx)
    return out_docx


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    p = build_srs_docx(root)
    print(f"Built SRS DOCX at: {p}")
