"""Build an interactive self-contained HTML dashboard with Power BI-style slicers and drill-down."""

from __future__ import annotations

import json
from pathlib import Path
import pandas as pd


def build_dashboard(project_root: Path) -> Path:
    proc_dir = project_root / "data" / "processed"
    fact = pd.read_csv(proc_dir / "fact_purchase_orders.csv")
    sup = pd.read_csv(proc_dir / "dim_supplier.csv")
    item = pd.read_csv(proc_dir / "dim_item.csv")
    wh = pd.read_csv(proc_dir / "dim_warehouse.csv")
    dt = pd.read_csv(proc_dir / "dim_date.csv")

    merged = (
        fact.merge(sup[["supplier_id", "supplier_name", "region", "contract_tier"]], on="supplier_id", how="left")
        .merge(item[["item_id", "item_name", "item_category"]], on="item_id", how="left")
        .merge(wh[["warehouse_id", "warehouse_name"]], on="warehouse_id", how="left")
        .merge(dt[["date_key", "year_month", "quarter_num"]], left_on="promised_date_key", right_on="date_key", how="left")
    )

    records = []
    for _, r in merged.iterrows():
        records.append({
            "po_line_id": r["po_line_id"],
            "po_number": r["po_number"],
            "supplier_id": r["supplier_id"],
            "supplier_name": r["supplier_name"],
            "contract_tier": r["contract_tier"],
            "warehouse_id": r["warehouse_id"],
            "warehouse_name": r["warehouse_name"],
            "item_name": r["item_name"],
            "item_category": r["item_category"],
            "promised_date": r["promised_date"],
            "actual_delivery_date": "" if pd.isna(r["actual_delivery_date"]) else str(r["actual_delivery_date"]),
            "year_month": r["year_month"],
            "quarter": f"Q{int(r['quarter_num'])}",
            "qty_ordered": int(r["qty_ordered"]),
            "qty_delivered": int(r["qty_delivered"]),
            "capped_qty_delivered": int(r["capped_qty_delivered"]),
            "order_value": float(r["order_value"]),
            "days_variance": None if pd.isna(r["days_variance"]) else int(r["days_variance"]),
            "delivery_status": r["delivery_status"],
            "is_due": int(r["is_due_for_eval"]),
            "is_on_time": int(r["is_on_time"]),
            "is_in_full": int(r["is_in_full"]),
            "is_otif": int(r["is_otif"]),
            "is_early": int(r["is_early"]),
            "is_partial": int(r["is_partial"]),
            "is_missing": int(r["is_missing_delivery_date"]),
            "dq_flag": r["data_quality_flag"],
        })

    data_json = json.dumps(records)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Supplier Delivery Performance Dashboard</title>
<script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
<style>
  :root {{
    --navy: #0F4C81; --bg: #F1F5F9; --card: #FFFFFF; --text: #0F172A;
    --muted: #64748B; --border: #E2E8F0; --green: #059669; --amber: #D97706; --red: #DC2626;
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: "Segoe UI", system-ui, sans-serif; background: var(--bg); color: var(--text); }}
  header {{ background: linear-gradient(135deg, #0F294A, #0F4C81); color: #fff; padding: 16px 24px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; }}
  header h1 {{ margin: 0; font-size: 1.35rem; }}
  header p {{ margin: 2px 0 0; font-size: 0.85rem; opacity: 0.85; }}
  .badge-bar {{ font-size: 0.8rem; background: rgba(255,255,255,0.14); padding: 6px 12px; border-radius: 6px; }}
  .container {{ max-width: 1400px; margin: 18px auto; padding: 0 18px 32px; }}
  .slicers {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; background: var(--card); padding: 14px; border-radius: 10px; border: 1px solid var(--border); margin-bottom: 16px; }}
  .slicer label {{ display: block; font-size: 0.74rem; font-weight: 700; text-transform: uppercase; color: var(--muted); margin-bottom: 4px; }}
  .slicer select, .slicer button {{ width: 100%; padding: 7px 10px; border-radius: 6px; border: 1px solid #CBD5E1; font-size: 0.88rem; background: #fff; }}
  .slicer button {{ background: var(--navy); color: #fff; border: none; cursor: pointer; font-weight: 600; margin-top: 18px; }}
  .slicer button:hover {{ background: #0B3A63; }}
  .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); gap: 12px; margin-bottom: 16px; }}
  .kpi {{ background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 14px 16px; border-left: 4px solid var(--navy); }}
  .kpi .lbl {{ font-size: 0.76rem; color: var(--muted); font-weight: 600; text-transform: uppercase; }}
  .kpi .val {{ font-size: 1.6rem; font-weight: 700; margin-top: 4px; }}
  .kpi .sub {{ font-size: 0.75rem; color: var(--muted); margin-top: 2px; }}
  .grid-2 {{ display: grid; grid-template-columns: 1.15fr 1fr; gap: 16px; margin-bottom: 16px; }}
  @media (max-width: 980px) {{ .grid-2 {{ grid-template-columns: 1fr; }} }}
  .panel {{ background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 14px 16px; margin-bottom: 16px; }}
  .panel h2 {{ margin: 0 0 10px; font-size: 1rem; color: #1E293B; display: flex; justify-content: space-between; align-items: center; }}
  .hint {{ font-size: 0.76rem; font-weight: 400; color: var(--muted); }}
  table {{ width: 100%; border-collapse: collapse; font-size: 0.84rem; }}
  th, td {{ padding: 8px 10px; border-bottom: 1px solid var(--border); text-align: left; }}
  th {{ background: #F8FAFC; font-weight: 700; color: #334155; font-size: 0.78rem; text-transform: uppercase; }}
  tr.clickable:hover {{ background: #EFF6FF; cursor: pointer; }}
  tr.selected {{ background: #DBEAFE; }}
  .pill {{ display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 0.74rem; font-weight: 700; }}
  .t1 {{ background: #D1FAE5; color: #065F46; }}
  .t2 {{ background: #DBEAFE; color: #1E40AF; }}
  .t3 {{ background: #FEF3C7; color: #92400E; }}
  .t4 {{ background: #FEE2E2; color: #991B1B; }}
  .table-wrap {{ max-height: 320px; overflow: auto; }}
  .example {{ margin: 12px 0; padding: 14px; background: #eff6ff; border-radius: 8px; }}
  .example summary {{ cursor: pointer; color: var(--navy); font-weight: 600; }}
  .example input {{ display: block; width: min(100%, 340px); margin: 12px 0; accent-color: var(--navy); }}
  .example output {{ display: block; line-height: 1.6; }}
</style>
</head>
<body>
<header>
  <div>
    <h1>Supplier Delivery Performance Dashboard</h1>
    <p>On-Time In-Full (OTIF) Verification & Composite Supplier Ranking | Reference Cut-off: 2026-01-15</p>
  </div>
  <div class="badge-bar">Score = 50% OTIF + 25% On-Time + 25% Fill Rate</div>
</header>

<div class="container">
  <div class="slicers">
    <div class="slicer">
      <label>Supplier (Click table row or select)</label>
      <select id="fSupplier"><option value="ALL">All 5 Suppliers</option></select>
    </div>
    <div class="slicer">
      <label>Warehouse</label>
      <select id="fWarehouse"><option value="ALL">All Warehouses</option></select>
    </div>
    <div class="slicer">
      <label>Item Category</label>
      <select id="fCategory"><option value="ALL">All Categories</option></select>
    </div>
    <div class="slicer">
      <label>Quarter</label>
      <select id="fQuarter"><option value="ALL">All Quarters (FY 2025)</option></select>
    </div>
    <div class="slicer">
      <label>Delivery Status</label>
      <select id="fStatus"><option value="ALL">All Statuses</option></select>
    </div>
    <div class="slicer">
      <button id="btnReset">Reset All Slicers</button>
    </div>
  </div>

  <div class="kpis" id="kpiRow"></div>

  <div class="panel">
    <h2>5-Supplier Ranking Scorecard <span class="hint">Click any supplier row to drill down across all charts & PO lines</span></h2>
    <details class="example" id="shipment">
      <summary>Why can an on-time shipment miss its target?</summary>
      <p>One sample order, 100 units due today. Move the slider to see how quantity affects the score. The example leaves the supplier rankings unchanged.</p>
      <label for="units">Units delivered on time</label>
      <input type="range" id="units" min="1" max="100" value="80">
      <output for="units" id="result" aria-live="polite"></output>
      <p>The ranking gives 50% weight to on-time in-full (OTIF), 25% to on-time delivery and 25% to fill rate. Even one missing unit loses the OTIF credit for this order.</p>
    </details>
    <div style="overflow-x:auto;">
      <table id="scorecardTable">
        <thead>
          <tr>
            <th>Rank</th><th>Supplier</th><th>Due POs</th><th>On-Time %</th>
            <th>In-Full %</th><th>OTIF %</th><th>Fill Rate %</th>
            <th>Early %</th><th>Partial %</th><th>Missing %</th>
            <th>Avg Var (d)</th><th>Score</th><th>Tier</th>
          </tr>
        </thead>
        <tbody></tbody>
      </table>
    </div>
  </div>

  <div class="grid-2">
    <div class="panel">
      <h2>Supplier OTIF %, On-Time % & Composite Score</h2>
      <div id="chartRanking" style="height:330px;"></div>
    </div>
    <div class="panel">
      <h2>Edge-Case Delivery Breakdown (Early, Partial, Missing)</h2>
      <div id="chartStatus" style="height:330px;"></div>
    </div>
  </div>

  <div class="grid-2">
    <div class="panel">
      <h2>Monthly OTIF % Trend (Promised Month)</h2>
      <div id="chartTrend" style="height:320px;"></div>
    </div>
    <div class="panel">
      <h2>Warehouse / Item Drill-Down (OTIF % by Warehouse & Category)</h2>
      <div id="chartDrill" style="height:320px;"></div>
    </div>
  </div>

  <div class="panel">
    <h2>PO Line Exception & Audit Explorer <span class="hint" id="lineCountHint"></span></h2>
    <div class="table-wrap">
      <table id="detailTable">
        <thead>
          <tr>
            <th>PO Line</th><th>Supplier</th><th>Warehouse</th><th>Item</th>
            <th>Promised</th><th>Actual</th><th>Var (d)</th>
            <th>Ord / Del</th><th>Status</th><th>DQ Flag</th>
          </tr>
        </thead>
        <tbody></tbody>
      </table>
    </div>
  </div>
</div>

<script>
const RAW_DATA = {data_json};

function uniq(arr) {{ return [...new Set(arr)].sort(); }}
function round2(v) {{ return Math.round(v * 100) / 100; }}

const fSup = document.getElementById('fSupplier');
const fWh = document.getElementById('fWarehouse');
const fCat = document.getElementById('fCategory');
const fQtr = document.getElementById('fQuarter');
const fSt = document.getElementById('fStatus');

uniq(RAW_DATA.map(d => d.supplier_name)).forEach(v => fSup.add(new Option(v, v)));
uniq(RAW_DATA.map(d => d.warehouse_name)).forEach(v => fWh.add(new Option(v, v)));
uniq(RAW_DATA.map(d => d.item_category)).forEach(v => fCat.add(new Option(v, v)));
uniq(RAW_DATA.map(d => d.quarter)).forEach(v => fQtr.add(new Option(v, v)));
uniq(RAW_DATA.map(d => d.delivery_status)).forEach(v => fSt.add(new Option(v, v)));

[fSup, fWh, fCat, fQtr, fSt].forEach(el => el.addEventListener('change', renderAll));
const units = document.getElementById('units');
function explainDelivery() {{
  const delivered = units.valueAsNumber;
  const full = delivered === 100;
  const score = (full ? 50 : 0) + 25 + delivered * 0.25;
  const reason = full ? 'All units arrived on time.' : (100 - delivered) + ' short of the order quantity.';
  document.getElementById('result').textContent =
    delivered + ' of 100 delivered · Fill ' + delivered + '% · On time: Yes · In full: ' +
    (full ? 'Yes' : 'No') + ' · OTIF: ' + (full ? 'Pass' : 'Fail') +
    ' · Score for this order: ' + score.toFixed(2) + '/100. ' + reason;
}}
units.addEventListener('input', explainDelivery);
explainDelivery();

document.getElementById('btnReset').addEventListener('click', () => {{
  units.value = units.defaultValue;
  explainDelivery();
  [fSup, fWh, fCat, fQtr, fSt].forEach(el => el.value = 'ALL');
  renderAll();
}});

function getFiltered(ignoreSupplier = false) {{
  return RAW_DATA.filter(d =>
    (ignoreSupplier || fSup.value === 'ALL' || d.supplier_name === fSup.value) &&
    (fWh.value === 'ALL' || d.warehouse_name === fWh.value) &&
    (fCat.value === 'ALL' || d.item_category === fCat.value) &&
    (fQtr.value === 'ALL' || d.quarter === fQtr.value) &&
    (fSt.value === 'ALL' || d.delivery_status === fSt.value)
  );
}}

function tierInfo(score) {{
  if (score >= 85) return ['Tier 1 - Strategic', 't1'];
  if (score >= 75) return ['Tier 2 - Preferred', 't2'];
  if (score >= 65) return ['Tier 3 - Conditional', 't3'];
  return ['Tier 4 - At-Risk', 't4'];
}}

function computeScorecard(rows) {{
  const due = rows.filter(d => d.is_due === 1);
  const bySup = {{}};
  due.forEach(d => {{
    if (!bySup[d.supplier_name]) bySup[d.supplier_name] = [];
    bySup[d.supplier_name].push(d);
  }});
  const out = Object.entries(bySup).map(([name, list]) => {{
    const n = list.length;
    const ot = round2(list.reduce((a, b) => a + b.is_on_time, 0) * 100 / n);
    const inf = round2(list.reduce((a, b) => a + b.is_in_full, 0) * 100 / n);
    const otif = round2(list.reduce((a, b) => a + b.is_otif, 0) * 100 / n);
    const ordQty = list.reduce((a, b) => a + b.qty_ordered, 0);
    const capQty = list.reduce((a, b) => a + b.capped_qty_delivered, 0);
    const fill = ordQty ? round2(capQty * 100 / ordQty) : 0;
    const early = round2(list.reduce((a, b) => a + b.is_early, 0) * 100 / n);
    const part = round2(list.reduce((a, b) => a + b.is_partial, 0) * 100 / n);
    const miss = round2(list.reduce((a, b) => a + b.is_missing, 0) * 100 / n);
    const vars = list.filter(b => b.days_variance !== null).map(b => b.days_variance);
    const avgVar = vars.length ? round2(vars.reduce((a, b) => a + b, 0) / vars.length) : 0;
    const score = round2(0.50 * otif + 0.25 * ot + 0.25 * fill);
    return {{ name, n, ot, inf, otif, fill, early, part, miss, avgVar, score }};
  }});
  out.sort((a, b) => b.score - a.score || b.otif - a.otif || b.fill - a.fill || a.avgVar - b.avgVar);
  out.forEach((r, i) => r.rank = i + 1);
  return out;
}}

function renderAll() {{
  const filtered = getFiltered(false);
  const due = filtered.filter(d => d.is_due === 1);
  const n = due.length;
  const otifPct = n ? round2(due.reduce((a, b) => a + b.is_otif, 0) * 100 / n) : 0;
  const otPct = n ? round2(due.reduce((a, b) => a + b.is_on_time, 0) * 100 / n) : 0;
  const infPct = n ? round2(due.reduce((a, b) => a + b.is_in_full, 0) * 100 / n) : 0;
  const ordQ = due.reduce((a, b) => a + b.qty_ordered, 0);
  const capQ = due.reduce((a, b) => a + b.capped_qty_delivered, 0);
  const fillPct = ordQ ? round2(capQ * 100 / ordQ) : 0;
  const atRiskVal = due.filter(d => d.is_otif === 0).reduce((a, b) => a + b.order_value, 0);

  document.getElementById('kpiRow').innerHTML = `
    <div class="kpi"><div class="lbl">OTIF Rate</div><div class="val">${{otifPct.toFixed(2)}}%</div><div class="sub">Primary reliability KPI</div></div>
    <div class="kpi"><div class="lbl">On-Time Rate</div><div class="val">${{otPct.toFixed(2)}}%</div><div class="sub">Includes early deliveries</div></div>
    <div class="kpi"><div class="lbl">In-Full Rate</div><div class="val">${{infPct.toFixed(2)}}%</div><div class="sub">Full quantity delivered</div></div>
    <div class="kpi"><div class="lbl">Fill Rate (Capped)</div><div class="val">${{fillPct.toFixed(2)}}%</div><div class="sub">${{capQ.toLocaleString()}} / ${{ordQ.toLocaleString()}} units</div></div>
    <div class="kpi"><div class="lbl">Due PO Lines</div><div class="val">${{n}}</div><div class="sub">${{filtered.length - n}} open future excluded</div></div>
    <div class="kpi" style="border-left-color:var(--red)"><div class="lbl">Non-OTIF Order Value</div><div class="val">$${{Math.round(atRiskVal).toLocaleString()}}</div><div class="sub">At-risk procurement spend</div></div>
  `;

  // Scorecard table (ignores supplier filter so all 5 stay visible & clickable, unless category/wh/quarter filters narrow it)
  const sc = computeScorecard(getFiltered(true));
  const tbody = document.querySelector('#scorecardTable tbody');
  tbody.innerHTML = sc.map(r => {{
    const [tLabel, tCls] = tierInfo(r.score);
    const sel = fSup.value === r.name ? 'selected' : '';
    return `<tr class="clickable ${{sel}}" data-sup="${{r.name}}">
      <td><strong>#${{r.rank}}</strong></td>
      <td><strong>${{r.name}}</strong></td>
      <td>${{r.n}}</td>
      <td>${{r.ot.toFixed(2)}}%</td>
      <td>${{r.inf.toFixed(2)}}%</td>
      <td><strong>${{r.otif.toFixed(2)}}%</strong></td>
      <td>${{r.fill.toFixed(2)}}%</td>
      <td>${{r.early.toFixed(2)}}%</td>
      <td>${{r.part.toFixed(2)}}%</td>
      <td>${{r.miss.toFixed(2)}}%</td>
      <td>${{r.avgVar.toFixed(2)}}</td>
      <td><strong>${{r.score.toFixed(2)}}</strong></td>
      <td><span class="pill ${{tCls}}">${{tLabel}}</span></td>
    </tr>`;
  }}).join('');

  tbody.querySelectorAll('tr').forEach(tr => {{
    tr.addEventListener('click', () => {{
      const s = tr.getAttribute('data-sup');
      fSup.value = (fSup.value === s) ? 'ALL' : s;
      renderAll();
    }});
  }});

  // Chart 1: Ranking
  const scRev = [...sc].reverse();
  Plotly.newPlot('chartRanking', [
    {{ y: scRev.map(r => r.name), x: scRev.map(r => r.ot), name: 'On-Time %', type: 'bar', orientation: 'h', marker: {{ color: '#38BDF8' }} }},
    {{ y: scRev.map(r => r.name), x: scRev.map(r => r.otif), name: 'OTIF %', type: 'bar', orientation: 'h', marker: {{ color: '#0F4C81' }} }},
    {{ y: scRev.map(r => r.name), x: scRev.map(r => r.score), name: 'Composite Score', type: 'bar', orientation: 'h', marker: {{ color: '#059669' }} }}
  ], {{ barmode: 'group', margin: {{ l: 165, r: 20, t: 10, b: 35 }}, xaxis: {{ range: [0, 105] }}, legend: {{ orientation: 'h', y: 1.12 }} }}, {{ displayModeBar: false }});

  // Chart 2: Delivery status stacked
  const statuses = ['ON_TIME_FULL', 'EARLY_FULL', 'ON_TIME_PARTIAL', 'EARLY_PARTIAL', 'LATE_FULL', 'LATE_PARTIAL', 'MISSING_OVERDUE'];
  const sColors = {{ ON_TIME_FULL: '#10B981', EARLY_FULL: '#3B82F6', ON_TIME_PARTIAL: '#F59E0B', EARLY_PARTIAL: '#FBBF24', LATE_FULL: '#EF4444', LATE_PARTIAL: '#B91C1C', MISSING_OVERDUE: '#64748B' }};
  const activeSups = uniq(due.map(d => d.supplier_name));
  const stTraces = statuses.map(st => ({{
    x: activeSups,
    y: activeSups.map(s => due.filter(d => d.supplier_name === s && d.delivery_status === st).length),
    name: st,
    type: 'bar',
    marker: {{ color: sColors[st] }}
  }}));
  Plotly.newPlot('chartStatus', stTraces, {{ barmode: 'stack', margin: {{ l: 40, r: 10, t: 10, b: 75 }}, legend: {{ font: {{ size: 10 }} }} }}, {{ displayModeBar: false }});

  // Chart 3: Monthly OTIF Trend
  const months = uniq(due.map(d => d.year_month));
  const trendTraces = activeSups.map(s => ({{
    x: months,
    y: months.map(m => {{
      const sub = due.filter(d => d.supplier_name === s && d.year_month === m);
      return sub.length ? round2(sub.reduce((a, b) => a + b.is_otif, 0) * 100 / sub.length) : null;
    }}),
    mode: 'lines+markers',
    name: s
  }}));
  Plotly.newPlot('chartTrend', trendTraces, {{ margin: {{ l: 45, r: 15, t: 10, b: 55 }}, yaxis: {{ range: [0, 108], title: 'OTIF %' }}, legend: {{ orientation: 'h', y: -0.25, font: {{ size: 10 }} }} }}, {{ displayModeBar: false }});

  // Chart 4: Warehouse x Category Drill-Down
  const whs = uniq(due.map(d => d.warehouse_name));
  const cats = uniq(due.map(d => d.item_category));
  const drillTraces = cats.map(c => ({{
    x: whs,
    y: whs.map(w => {{
      const sub = due.filter(d => d.warehouse_name === w && d.item_category === c);
      return sub.length ? round2(sub.reduce((a, b) => a + b.is_otif, 0) * 100 / sub.length) : 0;
    }}),
    name: c,
    type: 'bar'
  }}));
  Plotly.newPlot('chartDrill', drillTraces, {{ barmode: 'group', margin: {{ l: 45, r: 15, t: 10, b: 55 }}, yaxis: {{ range: [0, 108], title: 'OTIF %' }}, legend: {{ orientation: 'h', y: -0.25, font: {{ size: 10 }} }} }}, {{ displayModeBar: false }});

  // Detail Table (show non-OTIF & early/open lines first)
  const sortedDetail = [...filtered].sort((a, b) => (a.is_otif - b.is_otif) || b.promised_date.localeCompare(a.promised_date));
  document.getElementById('lineCountHint').textContent = `Showing ${{Math.min(sortedDetail.length, 150)}} of ${{sortedDetail.length}} filtered PO lines (exceptions first)`;
  document.querySelector('#detailTable tbody').innerHTML = sortedDetail.slice(0, 150).map(d => `
    <tr>
      <td>${{d.po_line_id}}</td>
      <td>${{d.supplier_name}}</td>
      <td>${{d.warehouse_name}}</td>
      <td>${{d.item_name}}</td>
      <td>${{d.promised_date}}</td>
      <td>${{d.actual_delivery_date || '<i>Missing</i>'}}</td>
      <td>${{d.days_variance === null ? '-' : d.days_variance}}</td>
      <td>${{d.qty_ordered}} / ${{d.qty_delivered}}</td>
      <td><strong>${{d.delivery_status}}</strong></td>
      <td>${{d.dq_flag}}</td>
    </tr>
  `).join('');
}}

renderAll();
</script>
</body>
</html>
"""
    out_path = project_root / "dashboard" / "index.html"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")
    return out_path


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    p = build_dashboard(root)
    print(f"Built interactive dashboard at: {p}")
