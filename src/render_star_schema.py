"""Render a clean Star Schema diagram PNG for documentation and README."""

from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch


def draw_table_box(ax, x, y, w, h, title, fields, header_color="#1B365D", body_color="#F8FAFC"):
    """Draw a database table box with header and field list."""
    # Body
    body = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.02,rounding_size=0.08",
        facecolor=body_color, edgecolor="#475569", linewidth=1.4, zorder=2
    )
    ax.add_patch(body)

    # Header band
    header_h = 0.42
    header = FancyBboxPatch(
        (x, y + h - header_h), w, header_h,
        boxstyle="round,pad=0.02,rounding_size=0.06",
        facecolor=header_color, edgecolor="#1E293B", linewidth=1.2, zorder=3
    )
    ax.add_patch(header)
    ax.text(x + w / 2, y + h - header_h / 2, title, color="white", fontsize=10,
            fontweight="bold", ha="center", va="center", zorder=4, family="DejaVu Sans")

    # Fields
    line_y = y + h - header_h - 0.22
    for field in fields:
        ax.text(x + 0.12, line_y, field, color="#0F172A", fontsize=8.2,
                ha="left", va="center", zorder=4, family="DejaVu Sans Mono")
        line_y -= 0.23


def render_star_schema(out_path: Path) -> None:
    """Create docs/star_schema_diagram.png."""
    fig, ax = plt.subplots(figsize=(13.5, 8.2), dpi=180)
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 9)
    ax.axis("off")
    fig.patch.set_facecolor("#FFFFFF")

    ax.text(
        7.0, 8.65,
        "Supplier Delivery Performance — Star Schema Data Model",
        ha="center", va="center", fontsize=14, fontweight="bold", color="#0F172A"
    )
    ax.text(
        7.0, 8.32,
        "Grain: 1 Purchase Order Line (po_line_id) | Conformed Dimensions & Role-Playing Date Keys",
        ha="center", va="center", fontsize=9.5, color="#475569"
    )

    # Center Fact Table
    fact_fields = [
        "PK  po_line_id (VARCHAR2)",
        "    po_number (VARCHAR2)",
        "FK  supplier_id -> DIM_SUPPLIER",
        "FK  item_id -> DIM_ITEM",
        "FK  warehouse_id -> DIM_WAREHOUSE",
        "FK  order_date_key -> DIM_DATE",
        "FK  promised_date_key -> DIM_DATE",
        "FK  actual_date_key -> DIM_DATE (NULL)",
        "    qty_ordered, qty_delivered",
        "    capped_qty_delivered, unit_price",
        "    order_value, delivered_value",
        "    days_variance, delivery_status",
        "    is_due_for_eval, is_on_time",
        "    is_in_full, is_otif",
        "    is_early, is_partial, is_missing_date",
    ]
    draw_table_box(ax, 4.7, 2.0, 4.6, 4.3, "FACT_PURCHASE_ORDERS", fact_fields, header_color="#0F4C81", body_color="#EFF6FF")

    # Left Top: DIM_SUPPLIER
    draw_table_box(
        ax, 0.3, 5.2, 3.3, 2.3,
        "DIM_SUPPLIER",
        [
            "PK  supplier_id",
            "    supplier_name",
            "    region",
            "    category_focus",
            "    contract_tier",
            "    sla_lead_time_days",
        ],
        header_color="#1E6B52",
    )

    # Left Bottom: DIM_ITEM
    draw_table_box(
        ax, 0.3, 1.3, 3.3, 2.1,
        "DIM_ITEM",
        [
            "PK  item_id",
            "    sku_code",
            "    item_name",
            "    item_category",
            "    standard_unit_cost",
        ],
        header_color="#1E6B52",
    )

    # Right Top: DIM_WAREHOUSE
    draw_table_box(
        ax, 10.4, 5.4, 3.3, 1.9,
        "DIM_WAREHOUSE",
        [
            "PK  warehouse_id",
            "    warehouse_name",
            "    region",
            "    city",
        ],
        header_color="#1E6B52",
    )

    # Right Bottom: DIM_DATE
    draw_table_box(
        ax, 10.4, 1.1, 3.3, 2.6,
        "DIM_DATE (Role-Playing)",
        [
            "PK  date_key (YYYYMMDD)",
            "    full_date (DATE)",
            "    year_num",
            "    quarter_num",
            "    month_num, month_name",
            "    year_month",
            "    week_of_year",
        ],
        header_color="#6D28D9",
    )

    # Relationship arrows (1 -> N pointing to Fact)
    arrow_kw = dict(arrowstyle="-|>", color="#334155", lw=1.6, mutation_scale=13)
    ax.annotate("", xy=(4.68, 5.3), xytext=(3.62, 6.2), arrowprops=arrow_kw)
    ax.text(4.12, 6.02, "1 : N", fontsize=8.5, fontweight="bold", color="#334155", ha="center")

    ax.annotate("", xy=(4.68, 3.2), xytext=(3.62, 2.4), arrowprops=arrow_kw)
    ax.text(4.12, 2.98, "1 : N", fontsize=8.5, fontweight="bold", color="#334155", ha="center")

    ax.annotate("", xy=(9.32, 5.3), xytext=(10.38, 6.2), arrowprops=arrow_kw)
    ax.text(9.88, 6.02, "1 : N", fontsize=8.5, fontweight="bold", color="#334155", ha="center")

    ax.annotate("", xy=(9.32, 3.3), xytext=(10.38, 2.5), arrowprops=arrow_kw)
    ax.text(9.88, 3.15, "1 : N (3x)", fontsize=8.2, fontweight="bold", color="#6D28D9", ha="center")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    plt.savefig(out_path, dpi=180, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    render_star_schema(root / "docs" / "star_schema_diagram.png")
    print("Saved docs/star_schema_diagram.png")
