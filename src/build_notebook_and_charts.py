"""Build the Jupyter notebook and generate static charts + animated walkthrough GIF."""

from __future__ import annotations

from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import nbformat as nbf
import numpy as np
import pandas as pd


def create_notebook(project_root: Path) -> Path:
    """Create notebooks/supplier_delivery_analysis.ipynb ready for nbconvert execution."""
    nb = nbf.v4.new_notebook()
    cells = [
        nbf.v4.new_markdown_cell(
            "# Supplier Delivery Performance & OTIF Verification Notebook\n\n"
            "This notebook audits the raw Purchase Order (PO) extract, validates data cleaning rules, "
            "verifies On-Time In-Full (OTIF) rates across all **5 suppliers**, analyzes edge cases "
            "(**early deliveries**, **missing delivery dates**, **partial shipments**), and visualizes the supplier ranking."
        ),
        nbf.v4.new_code_cell(
            "import json\n"
            "from pathlib import Path\n"
            "import pandas as pd\n"
            "import matplotlib.pyplot as plt\n"
            "import seaborn as sns\n\n"
            "sns.set_theme(style='whitegrid')\n"
            "ROOT = Path('..').resolve()\n"
            "raw_df = pd.read_csv(ROOT / 'data' / 'raw' / 'purchase_orders_raw.csv')\n"
            "fact_df = pd.read_csv(ROOT / 'data' / 'processed' / 'fact_purchase_orders.csv')\n"
            "dim_sup = pd.read_csv(ROOT / 'data' / 'processed' / 'dim_supplier.csv')\n"
            "dim_wh = pd.read_csv(ROOT / 'data' / 'processed' / 'dim_warehouse.csv')\n"
            "dim_item = pd.read_csv(ROOT / 'data' / 'processed' / 'dim_item.csv')\n"
            "dim_date = pd.read_csv(ROOT / 'data' / 'processed' / 'dim_date.csv')\n"
            "scorecard = pd.read_csv(ROOT / 'outputs' / 'supplier_scorecard_python.csv')\n"
            "dq_metrics = json.loads((ROOT / 'outputs' / 'data_quality_metrics.json').read_text())\n"
            "print(f'Raw rows: {len(raw_df)} | Cleaned rows: {len(fact_df)} | Due rows evaluated: {dq_metrics[\"due_po_lines_evaluated\"]}')"
        ),
        nbf.v4.new_markdown_cell("## 1. Data Quality Audit Summary"),
        nbf.v4.new_code_cell(
            "print(json.dumps(dq_metrics, indent=2))\n"
            "quarantine = pd.read_csv(ROOT / 'data' / 'processed' / 'quarantined_po_lines.csv')\n"
            "quarantine[['po_line_id', 'supplier_id', 'order_date', 'actual_delivery_date', 'qty_ordered', 'qty_delivered', 'quarantine_reason']]"
        ),
        nbf.v4.new_markdown_cell("## 2. Verified 5-Supplier Scorecard & Composite Ranking"),
        nbf.v4.new_code_cell(
            "display_cols = [\n"
            "    'supplier_rank', 'supplier_id', 'supplier_name', 'total_due_po_lines',\n"
            "    'on_time_rate_pct', 'in_full_rate_pct', 'otif_rate_pct', 'fill_rate_pct',\n"
            "    'early_delivery_rate_pct', 'partial_shipment_rate_pct', 'missing_date_rate_pct',\n"
            "    'avg_days_variance', 'composite_score', 'performance_tier'\n"
            "]\n"
            "scorecard[display_cols]"
        ),
        nbf.v4.new_markdown_cell("## 3. Edge-Case Breakdown by Supplier (Early, Partial, Missing Dates)"),
        nbf.v4.new_code_cell(
            "due = fact_df[fact_df['is_due_for_eval'] == 1].merge(dim_sup[['supplier_id', 'supplier_name']], on='supplier_id')\n"
            "status_ct = pd.crosstab(due['supplier_name'], due['delivery_status'])\n"
            "status_ct"
        ),
        nbf.v4.new_code_cell(
            "fig, axes = plt.subplots(1, 2, figsize=(14, 5))\n"
            "sc_sorted = scorecard.sort_values('composite_score', ascending=True)\n"
            "axes[0].barh(sc_sorted['supplier_name'], sc_sorted['otif_rate_pct'], color='#0F4C81', label='OTIF %')\n"
            "axes[0].axvline(80, color='#DC2626', linestyle='--', linewidth=1.2, label='Target 80% OTIF')\n"
            "axes[0].set_title('Supplier OTIF Rate (%)')\n"
            "axes[0].set_xlim(0, 105)\n"
            "axes[0].legend()\n\n"
            "edge_melt = scorecard.melt(\n"
            "    id_vars='supplier_name',\n"
            "    value_vars=['early_delivery_rate_pct', 'partial_shipment_rate_pct', 'missing_date_rate_pct'],\n"
            "    var_name='Edge Case', value_name='Rate (%)'\n"
            ")\n"
            "sns.barplot(data=edge_melt, y='supplier_name', x='Rate (%)', hue='Edge Case', ax=axes[1])\n"
            "axes[1].set_title('Edge-Case Rates by Supplier (%)')\n"
            "plt.tight_layout()\n"
            "plt.show()"
        ),
    ]
    nb["cells"] = cells
    nb_path = project_root / "notebooks" / "supplier_delivery_analysis.ipynb"
    nb_path.parent.mkdir(parents=True, exist_ok=True)
    with nb_path.open("w", encoding="utf-8") as f:
        nbf.write(nb, f)
    return nb_path


def generate_figures_and_gif(project_root: Path) -> None:
    """Save static report PNGs and an animated walkthrough GIF."""
    fig_dir = project_root / "reports" / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    sc = pd.read_csv(project_root / "outputs" / "supplier_scorecard_python.csv")
    monthly = pd.read_csv(project_root / "outputs" / "monthly_trend_python.csv")
    fact = pd.read_csv(project_root / "data" / "processed" / "fact_purchase_orders.csv")
    dim_sup = pd.read_csv(project_root / "data" / "processed" / "dim_supplier.csv")

    plt.rcParams["figure.facecolor"] = "#FFFFFF"
    plt.rcParams["axes.edgecolor"] = "#CBD5E1"

    # Figure 1: Supplier Ranking & KPI Comparison
    fig, ax = plt.subplots(figsize=(10.5, 5.2), dpi=160)
    sc_plot = sc.sort_values("composite_score", ascending=True)
    y = np.arange(len(sc_plot))
    h = 0.24
    ax.barh(y + h, sc_plot["on_time_rate_pct"], height=h, color="#0284C7", label="On-Time %")
    ax.barh(y, sc_plot["otif_rate_pct"], height=h, color="#0F4C81", label="OTIF %")
    ax.barh(y - h, sc_plot["composite_score"], height=h, color="#059669", label="Composite Score")
    ax.axvline(80, color="#DC2626", linestyle="--", lw=1.2, label="80% Target")
    ax.set_yticks(y)
    ax.set_yticklabels([f"#{int(r)} {n}" for r, n in zip(sc_plot["supplier_rank"], sc_plot["supplier_name"])], fontsize=9.5)
    ax.set_xlim(0, 108)
    ax.set_xlabel("Percentage / Score (0-100)")
    ax.set_title("5-Supplier Performance Ranking: On-Time %, OTIF %, and Composite Score", fontweight="bold", pad=12)
    for idx, (_, row) in enumerate(sc_plot.iterrows()):
        ax.text(row["composite_score"] + 1.0, idx - h, f"{row['composite_score']:.2f}", va="center", fontsize=8.5, fontweight="bold", color="#065F46")
        ax.text(row["otif_rate_pct"] + 1.0, idx, f"{row['otif_rate_pct']:.1f}%", va="center", fontsize=8.2, color="#0F4C81")
    ax.legend(loc="lower right", frameon=True)
    ax.grid(axis="x", linestyle=":", alpha=0.6)
    plt.tight_layout()
    plt.savefig(fig_dir / "supplier_ranking_comparison.png", dpi=160)
    plt.close(fig)

    # Figure 2: Edge Case Breakdown
    fig, ax = plt.subplots(figsize=(10.5, 5.0), dpi=160)
    due = fact[fact["is_due_for_eval"] == 1].merge(dim_sup[["supplier_id", "supplier_name"]], on="supplier_id")
    status_order = ["ON_TIME_FULL", "EARLY_FULL", "ON_TIME_PARTIAL", "EARLY_PARTIAL", "LATE_FULL", "LATE_PARTIAL", "MISSING_OVERDUE"]
    palette = {
        "ON_TIME_FULL": "#10B981",
        "EARLY_FULL": "#3B82F6",
        "ON_TIME_PARTIAL": "#F59E0B",
        "EARLY_PARTIAL": "#FBBF24",
        "LATE_FULL": "#EF4444",
        "LATE_PARTIAL": "#B91C1C",
        "MISSING_OVERDUE": "#64748B",
    }
    ct = pd.crosstab(due["supplier_name"], due["delivery_status"]).reindex(columns=status_order, fill_value=0)
    ct = ct.loc[sc.sort_values("supplier_rank")["supplier_name"]]
    ct.plot(kind="barh", stacked=True, color=[palette[c] for c in status_order], ax=ax, width=0.62)
    ax.invert_yaxis()
    ax.set_xlabel("Purchase Order Lines (Due POs)")
    ax.set_ylabel("")
    ax.set_title("Delivery Status Breakdown by Supplier (Highlighting Early, Partial & Missing Dates)", fontweight="bold", pad=12)
    ax.legend(title="Delivery Status", bbox_to_anchor=(1.02, 1), loc="upper left", fontsize=8.5)
    plt.tight_layout()
    plt.savefig(fig_dir / "edge_case_breakdown.png", dpi=160)
    plt.close(fig)

    # Figure 3: Monthly OTIF Trend
    fig, ax = plt.subplots(figsize=(11, 4.8), dpi=160)
    for sup_name, grp in monthly.groupby("supplier_name"):
        grp_s = grp.sort_values("year_month")
        ax.plot(grp_s["year_month"], grp_s["otif_rate_pct"], marker="o", lw=2, label=sup_name)
    ax.axhline(80, color="#DC2626", linestyle="--", lw=1.0, alpha=0.7, label="80% Target")
    ax.set_ylim(0, 108)
    ax.set_title("Monthly OTIF % Trend Across FY 2025 (Promised Month)", fontweight="bold", pad=12)
    ax.set_ylabel("OTIF Rate (%)")
    ax.tick_params(axis="x", rotation=35)
    ax.grid(True, linestyle=":", alpha=0.6)
    ax.legend(bbox_to_anchor=(1.02, 1), loc="upper left", fontsize=8.5)
    plt.tight_layout()
    plt.savefig(fig_dir / "monthly_otif_trend.png", dpi=160)
    plt.close(fig)

    # Figure 4: Animated Dashboard Walkthrough GIF (Demo Visual)
    fig, ax = plt.subplots(figsize=(10, 5.4), dpi=110)

    def update_frame(frame_idx: int):
        ax.clear()
        ax.axis("off")
        if frame_idx == 0:
            ax.text(0.5, 0.72, "Supplier Delivery Performance Dashboard", ha="center", va="center", fontsize=20, fontweight="bold", color="#0F4C81")
            ax.text(0.5, 0.56, "Project #26 | Operations, IT & Supply Chain Analytics", ha="center", va="center", fontsize=12, color="#334155")
            ax.text(0.5, 0.40, "469 Raw PO Lines -> 450 Cleaned -> 435 Due Lines Evaluated Across 5 Suppliers", ha="center", va="center", fontsize=11, color="#059669", fontweight="bold")
            ax.text(0.5, 0.24, "Stack: Python ETL + Oracle SQL Star Schema + Power BI / Interactive Dashboard", ha="center", va="center", fontsize=10, color="#64748B")
        elif frame_idx == 1:
            ax.axis("on")
            sc_s = sc.sort_values("composite_score", ascending=True)
            colors = ["#DC2626" if t.endswith("At-Risk") else "#F59E0B" if t.endswith("Conditional") else "#0284C7" if t.endswith("Preferred") else "#059669" for t in sc_s["performance_tier"]]
            ax.barh(sc_s["supplier_name"], sc_s["composite_score"], color=colors, height=0.55)
            ax.set_xlim(0, 108)
            ax.set_title("Step 1: Verified 5-Supplier Composite Ranking Score (0-100)", fontweight="bold")
            for i, (_, r) in enumerate(sc_s.iterrows()):
                ax.text(r["composite_score"] + 1.2, i, f"Rank #{int(r['supplier_rank'])} | {r['composite_score']:.2f} ({r['performance_tier']})", va="center", fontsize=8.8, fontweight="bold")
        elif frame_idx == 2:
            ax.axis("on")
            sc_s = sc.sort_values("otif_rate_pct", ascending=True)
            y_pos = np.arange(len(sc_s))
            ax.barh(y_pos + 0.16, sc_s["on_time_rate_pct"], height=0.3, color="#38BDF8", label="On-Time %")
            ax.barh(y_pos - 0.16, sc_s["otif_rate_pct"], height=0.3, color="#0F4C81", label="OTIF %")
            ax.axvline(80, color="#DC2626", linestyle="--", lw=1.2)
            ax.set_yticks(y_pos)
            ax.set_yticklabels(sc_s["supplier_name"])
            ax.set_xlim(0, 108)
            ax.set_title("Step 2: On-Time % vs OTIF % Gap (Driven by Partial Shipments)", fontweight="bold")
            ax.legend(loc="lower right")
        elif frame_idx == 3:
            ax.axis("on")
            sc_s = sc.sort_values("supplier_rank", ascending=False)
            y_pos = np.arange(len(sc_s))
            ax.barh(y_pos + 0.22, sc_s["early_delivery_rate_pct"], height=0.22, color="#3B82F6", label="Early %")
            ax.barh(y_pos, sc_s["partial_shipment_rate_pct"], height=0.22, color="#F59E0B", label="Partial %")
            ax.barh(y_pos - 0.22, sc_s["missing_date_rate_pct"], height=0.22, color="#64748B", label="Missing Date %")
            ax.set_yticks(y_pos)
            ax.set_yticklabels(sc_s["supplier_name"])
            ax.set_xlim(0, 55)
            ax.set_title("Step 3: Edge-Case Risk Profile (Early Congestion, Partials, Missing Dates)", fontweight="bold")
            ax.legend(loc="lower right")
        else:
            ax.text(0.5, 0.72, "Key Recommendations", ha="center", va="center", fontsize=17, fontweight="bold", color="#0F4C81")
            bullets = [
                "1. Expand allocation with #1 Apex Industrial (93.10% OTIF, 0% Partials)",
                "2. Enforce delivery windows on #3 Meridian Logistics (45.98% Early)",
                "3. Corrective Action Plan for #4 Crestline Metals (18.39% Partial Shipments)",
                "4. Dual-source #5 Zenith Hydraulics (50.57% OTIF, 11.49% Missing Dates)",
            ]
            for idx, b in enumerate(bullets):
                ax.text(0.08, 0.54 - idx * 0.11, b, ha="left", va="center", fontsize=11, color="#1E293B")

    ani = animation.FuncAnimation(fig, update_frame, frames=5, interval=2600, repeat=True)
    ani.save(fig_dir / "dashboard_walkthrough.gif", writer="pillow", fps=0.4)
    plt.close(fig)


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    nb_path = create_notebook(root)
    generate_figures_and_gif(root)
    print(f"Created notebook: {nb_path} and generated figures + walkthrough GIF.")
