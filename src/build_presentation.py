"""Generate an executive 16:9 PowerPoint presentation (.pptx) for Project #26."""

from __future__ import annotations

import json
from pathlib import Path
import pandas as pd
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt

NAVY = RGBColor(15, 76, 129)
DARK = RGBColor(15, 23, 42)
MUTED = RGBColor(100, 116, 139)
TEAL = RGBColor(5, 150, 105)
AMBER = RGBColor(217, 119, 6)
RED = RGBColor(220, 38, 38)
LIGHT_BG = RGBColor(241, 245, 249)
WHITE = RGBColor(255, 255, 255)


def add_header(slide, title_text: str, subtitle_text: str = "") -> None:
    band = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(1.05))
    band.fill.solid()
    band.fill.fore_color.rgb = NAVY
    band.line.fill.background()

    tf = band.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title_text
    p.font.size = Pt(24)
    p.font.bold = True
    p.font.color.rgb = WHITE
    if subtitle_text:
        p2 = tf.add_paragraph()
        p2.text = subtitle_text
        p2.font.size = Pt(12)
        p2.font.color.rgb = RGBColor(203, 213, 225)


def add_bullets(slide, left: float, top: float, width: float, height: float, items: list[tuple[str, str]], font_size: int = 14) -> None:
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    for idx, (lead, body) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(8)
        r1 = p.add_run()
        r1.text = f"• {lead}: " if lead else "• "
        r1.font.bold = True
        r1.font.size = Pt(font_size)
        r1.font.color.rgb = NAVY
        r2 = p.add_run()
        r2.text = body
        r2.font.size = Pt(font_size)
        r2.font.color.rgb = DARK


def build_presentation(project_root: Path) -> Path:
    sc = pd.read_csv(project_root / "outputs" / "supplier_scorecard_python.csv")
    dq = json.loads((project_root / "outputs" / "data_quality_metrics.json").read_text())

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # Slide 1: Cover Slide
    s1 = prs.slides.add_slide(blank)
    bg = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
    bg.fill.solid()
    bg.fill.fore_color.rgb = NAVY
    bg.line.fill.background()

    tb = s1.shapes.add_textbox(Inches(0.9), Inches(1.8), Inches(11.5), Inches(3.8))
    tf = tb.text_frame
    tf.word_wrap = True
    p1 = tf.paragraphs[0]
    p1.text = "Supplier Delivery Performance Dashboard"
    p1.font.size = Pt(40)
    p1.font.bold = True
    p1.font.color.rgb = WHITE

    p2 = tf.add_paragraph()
    p2.text = "Project #26 | Operations, IT & Supply Chain Analytics (HCL Tech Submission)"
    p2.font.size = Pt(18)
    p2.font.color.rgb = RGBColor(147, 197, 253)
    p2.space_before = Pt(14)

    p3 = tf.add_paragraph()
    p3.text = "Python OTIF Pipeline  •  Oracle SQL Star Schema & Scorecards  •  Power BI Ranking Dashboard"
    p3.font.size = Pt(15)
    p3.font.color.rgb = RGBColor(226, 232, 240)
    p3.space_before = Pt(28)

    p4 = tf.add_paragraph()
    p4.text = f"Reference Evaluation Date: {dq['reference_date']}  |  5 Strategic Suppliers  |  {dq['due_po_lines_evaluated']} Due PO Lines Evaluated"
    p4.font.size = Pt(13)
    p4.font.color.rgb = RGBColor(167, 243, 208)
    p4.space_before = Pt(10)

    # Slide 2: Problem Statement & Edge Cases
    s2 = prs.slides.add_slide(blank)
    add_header(s2, "1. Business Problem & Edge-Case Handling", "Standardizing OTIF measurement across 5 suppliers and 3 regional warehouses")
    add_bullets(s2, 0.7, 1.4, 11.9, 5.5, [
        ("Business Challenge", "Recurring stockouts, backorders, and receiving-dock spikes caused by late/unconfirmed shipments, partial quantities, and messy ERP extracts."),
        ("Early Deliveries (106 lines)", "Counted as On-Time (days_variance <= 0) for SLA compliance, while tracking Early Rate % separately and flagging >5 days early as dock congestion risk."),
        ("Missing Delivery Dates (21 overdue + 15 open)", "Past-due missing dates (promised <= 2026-01-15) are penalized as NOT OTIF; active future orders (promised > 2026-01-15) are excluded as IN_TRANSIT_OPEN."),
        ("Partial Shipments (41 lines, 32 on-time)", "Arriving on time with <100% ordered quantity fails In-Full & OTIF. Fill Rate caps each PO line at 100% so over-deliveries cannot mask shortfalls."),
        ("Composite Ranking Formula", "Composite Score = 0.50 × OTIF Rate % + 0.25 × On-Time Rate % + 0.25 × Fill Rate % (reproduced identically in Python, Oracle SQL, and Power BI DAX)."),
    ], font_size=15)

    # Slide 3: Star Schema Architecture
    s3 = prs.slides.add_slide(blank)
    add_header(s3, "2. Star Schema Data Model & Oracle SQL Warehouse", "Conformed dimensions and role-playing calendar keys centered on FACT_PURCHASE_ORDERS")
    schema_img = project_root / "docs" / "star_schema_diagram.png"
    if schema_img.exists():
        s3.shapes.add_picture(str(schema_img), Inches(0.6), Inches(1.25), width=Inches(8.3))
    add_bullets(s3, 9.1, 1.4, 3.8, 5.4, [
        ("Fact Grain", "1 PO line (po_line_id) with pre-computed & SQL-verified OTIF flags."),
        ("Oracle DDL", "PK, FK, CHECK constraints, and composite indexes in 01_ddl_star_schema.sql."),
        ("Load Scripts", "SQL*Loader (.ctl) + generated 450-row INSERT script."),
        ("Scorecard Views", "VW_PO_DELIVERY_CLASSIFIED, VW_SUPPLIER_KPI_SCORECARD, VW_SUPPLIER_RANKING."),
    ], font_size=13)

    # Slide 4: Data Quality & ETL Reconciliation
    s4 = prs.slides.add_slide(blank)
    add_header(s4, "3. Python ETL & Data-Quality Reconciliation", "Automated cleaning pipeline in src/clean_and_score_po.py & Jupyter notebook")
    add_bullets(s4, 0.7, 1.4, 11.9, 5.4, [
        ("Raw Extract Volume", f"{dq['raw_row_count']} raw PO lines -> {dq['duplicate_po_lines_removed']} duplicate extracts removed -> {dq['quarantined_rows']} invalid rows quarantined -> {dq['cleaned_total_po_lines']} clean rows."),
        ("Supplier Standardization", f"{dq['supplier_name_standardizations']} inconsistent supplier names (whitespace/casing/truncation) mapped to canonical supplier_id."),
        ("Date Normalization", f"{sum(dq['dates_reformatted'].values())} mixed-format dates (DD/MM/YYYY, MM-DD-YYYY, DD-Mon-YYYY) standardized to ISO YYYY-MM-DD."),
        ("Quarantine Audit", "2 rows with actual_delivery_date < order_date and 2 rows with non-positive/negative quantities isolated in quarantined_po_lines.csv."),
        ("Evaluation Split", f"{dq['due_po_lines_evaluated']} due PO lines evaluated (87 per supplier); {dq['open_future_po_lines_excluded']} open future PO lines excluded from denominator."),
    ], font_size=15)

    # Slide 5: Verified 5-Supplier Scorecard Table
    s5 = prs.slides.add_slide(blank)
    add_header(s5, "4. Verified 5-Supplier Scorecard & Ranking", "100% numeric parity verified between Python ETL and SQL aggregation (tests/test_kpi_and_sql_parity.py)")
    cols = ["Rank", "Supplier", "Due POs", "On-Time %", "In-Full %", "OTIF %", "Fill Rate %", "Early %", "Partial %", "Missing %", "Score", "Tier"]
    tbl_shape = s5.shapes.add_table(len(sc) + 1, len(cols), Inches(0.45), Inches(1.45), Inches(12.43), Inches(3.8))
    tbl = tbl_shape.table
    for c_idx, h in enumerate(cols):
        cell = tbl.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        cell.text = h
        p = cell.text_frame.paragraphs[0]
        p.font.size = Pt(11)
        p.font.bold = True
        p.font.color.rgb = WHITE

    for r_idx, (_, r) in enumerate(sc.iterrows(), start=1):
        vals = [
            f"#{int(r['supplier_rank'])}",
            r["supplier_name"],
            str(int(r["total_due_po_lines"])),
            f"{r['on_time_rate_pct']:.2f}%",
            f"{r['in_full_rate_pct']:.2f}%",
            f"{r['otif_rate_pct']:.2f}%",
            f"{r['fill_rate_pct']:.2f}%",
            f"{r['early_delivery_rate_pct']:.2f}%",
            f"{r['partial_shipment_rate_pct']:.2f}%",
            f"{r['missing_date_rate_pct']:.2f}%",
            f"{r['composite_score']:.2f}",
            r["performance_tier"],
        ]
        for c_idx, v in enumerate(vals):
            cell = tbl.cell(r_idx, c_idx)
            cell.text = v
            p = cell.text_frame.paragraphs[0]
            p.font.size = Pt(10.5)
            p.font.bold = c_idx in (0, 1, 5, 10)
            p.font.color.rgb = DARK

    note = s5.shapes.add_textbox(Inches(0.5), Inches(5.55), Inches(12.3), Inches(1.2))
    ntf = note.text_frame
    ntf.word_wrap = True
    np0 = ntf.paragraphs[0]
    np0.text = "Portfolio Totals (435 Due POs):  OTIF = 71.03%  |  On-Time = 78.39%  |  In-Full = 85.75%  |  Fill Rate = 92.60%  |  Only 2 of 5 suppliers meet the 80% OTIF target."
    np0.font.size = Pt(14)
    np0.font.bold = True
    np0.font.color.rgb = NAVY

    # Slide 6: Visual Ranking & Edge Case Charts
    s6 = prs.slides.add_slide(blank)
    add_header(s6, "5. Supplier Performance & Edge-Case Diagnostics", "Visualizing OTIF gaps driven by partial shipments, late arrivals, and missing dates")
    fig1 = project_root / "reports" / "figures" / "supplier_ranking_comparison.png"
    fig2 = project_root / "reports" / "figures" / "edge_case_breakdown.png"
    if fig1.exists():
        s6.shapes.add_picture(str(fig1), Inches(0.4), Inches(1.35), width=Inches(6.2))
    if fig2.exists():
        s6.shapes.add_picture(str(fig2), Inches(6.75), Inches(1.35), width=Inches(6.2))

    # Slide 7: Monthly OTIF Trend & Power BI Architecture
    s7 = prs.slides.add_slide(blank)
    add_header(s7, "6. Monthly Trend & Power BI Dashboard Architecture", "Interactive slicers (Supplier, Warehouse, Category, Quarter, Status) and item/PO drill-down")
    fig3 = project_root / "reports" / "figures" / "monthly_otif_trend.png"
    if fig3.exists():
        s7.shapes.add_picture(str(fig3), Inches(0.45), Inches(1.35), width=Inches(7.7))
    add_bullets(s7, 8.35, 1.4, 4.6, 5.5, [
        ("Power BI Assets", "DAX_Measures.dax, PowerQuery_M_Transformations.pq, SupplierTheme.json, POWERBI_BUILD_GUIDE.md."),
        ("Interactive HTML Mirror", "dashboard/index.html reproduces all Power BI slicers, KPI cards, ranking click-filtering & PO explorer."),
        ("Drill-Down Paths", "Supplier -> Item Category -> PO Line; Year -> Quarter -> Month; Warehouse -> Category."),
    ], font_size=13.5)

    # Slide 8: Executive Insights & Action Plan
    s8 = prs.slides.add_slide(blank)
    add_header(s8, "7. Key Insights & Procurement Action Plan", "Targeted interventions to recover at-risk spend and lift portfolio OTIF above 80%")
    add_bullets(s8, 0.7, 1.4, 11.9, 5.6, [
        ("P1 — Zenith Hydraulics Corp (#5, Score 60.48)", "43.2% of total spend ($3.31M) sits with the lowest-OTIF supplier (50.57% OTIF, 11.49% missing overdue dates). Resolve 10 overdue POs & dual-source critical valves."),
        ("P2 — Crestline Metals Co (#4, Score 73.22)", "Highest partial shipment rate (18.39%) drags OTIF to 62.07% despite 75.86% On-Time rate. Mandate 48-hr short-pick notice & CAP."),
        ("P3 — Meridian Logistics Supply (#3, Score 78.50)", "45.98% early deliveries + 16.09% partials cause receiving dock congestion. Enforce -2 to 0 day delivery window."),
        ("P4 — Strategic Partners (#1 Apex 94.30, #2 Nova 85.16)", "Expand contract volume and automate EDI receipts with Apex Industrial (93.10% OTIF, 0% partials) and Nova Components (80.46% OTIF)."),
    ], font_size=14.5)

    out_pptx = project_root / "presentation" / "Supplier_Delivery_Performance_Presentation.pptx"
    out_pptx.parent.mkdir(parents=True, exist_ok=True)
    prs.save(out_pptx)
    return out_pptx


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    p = build_presentation(root)
    print(f"Built PowerPoint presentation at: {p}")
