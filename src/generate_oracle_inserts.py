"""Generate Oracle-compatible INSERT script (02c_insert_fact_purchase_orders.sql) from cleaned CSV."""

from __future__ import annotations

from pathlib import Path
import pandas as pd


def sql_str(val: object) -> str:
    if pd.isna(val) or str(val).strip() == "":
        return "NULL"
    escaped = str(val).replace("'", "''")
    return f"'{escaped}'"


def sql_date(val: object) -> str:
    if pd.isna(val) or str(val).strip() == "":
        return "NULL"
    return f"DATE '{str(val).strip()}'"


def sql_num(val: object) -> str:
    if pd.isna(val) or str(val).strip() == "":
        return "NULL"
    f = float(val)
    if f.is_integer():
        return str(int(f))
    return f"{f:.2f}"


def generate_oracle_inserts(project_root: Path) -> Path:
    fact = pd.read_csv(project_root / "data" / "processed" / "fact_purchase_orders.csv")
    out_sql = project_root / "sql" / "oracle" / "02c_insert_fact_purchase_orders.sql"

    lines = [
        "-- ============================================================================",
        "-- 02c_insert_fact_purchase_orders.sql",
        "-- Auto-generated Oracle INSERT statements for FACT_PURCHASE_ORDERS (450 rows)",
        "-- ============================================================================",
        "SET DEFINE OFF;",
        "",
    ]

    cols = (
        "po_line_id, po_number, supplier_id, item_id, warehouse_id, "
        "order_date_key, promised_date_key, actual_date_key, "
        "order_date, promised_date, actual_delivery_date, "
        "qty_ordered, qty_delivered, capped_qty_delivered, "
        "unit_price, order_value, delivered_value, days_variance, "
        "delivery_status, is_due_for_eval, is_on_time, is_in_full, is_otif, "
        "is_early, is_partial, is_missing_delivery_date, data_quality_flag"
    )

    for _, r in fact.iterrows():
        vals = ", ".join([
            sql_str(r["po_line_id"]),
            sql_str(r["po_number"]),
            sql_str(r["supplier_id"]),
            sql_str(r["item_id"]),
            sql_str(r["warehouse_id"]),
            sql_num(r["order_date_key"]),
            sql_num(r["promised_date_key"]),
            sql_num(r["actual_date_key"]),
            sql_date(r["order_date"]),
            sql_date(r["promised_date"]),
            sql_date(r["actual_delivery_date"]),
            sql_num(r["qty_ordered"]),
            sql_num(r["qty_delivered"]),
            sql_num(r["capped_qty_delivered"]),
            sql_num(r["unit_price"]),
            sql_num(r["order_value"]),
            sql_num(r["delivered_value"]),
            sql_num(r["days_variance"]),
            sql_str(r["delivery_status"]),
            sql_num(r["is_due_for_eval"]),
            sql_num(r["is_on_time"]),
            sql_num(r["is_in_full"]),
            sql_num(r["is_otif"]),
            sql_num(r["is_early"]),
            sql_num(r["is_partial"]),
            sql_num(r["is_missing_delivery_date"]),
            sql_str(r["data_quality_flag"]),
        ])
        lines.append(f"INSERT INTO fact_purchase_orders ({cols}) VALUES ({vals});")

    lines.append("")
    lines.append("COMMIT;")
    out_sql.write_text("\n".join(lines), encoding="utf-8")
    return out_sql


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    p = generate_oracle_inserts(root)
    print(f"Generated {p}")
