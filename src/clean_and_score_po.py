"""Clean raw Purchase Order extracts, build star-schema CSVs, and compute supplier OTIF & scorecards.

Implements identical business rules as the Oracle SQL views and Power BI DAX measures.
"""

from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

REFERENCE_DATE = pd.Timestamp("2026-01-15")
DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%m-%d-%Y", "%d-%b-%Y")


def parse_mixed_date(val: Any) -> tuple[pd.Timestamp | pd.NaT, str]:
    """Parse multi-format date strings and return (Timestamp|NaT, status_tag)."""
    if pd.isna(val):
        return pd.NaT, "missing"
    text = str(val).strip()
    if text == "" or text.upper() in {"N/A", "NA", "TBD", "NULL", "NONE"}:
        return pd.NaT, "missing"
    for fmt in DATE_FORMATS:
        try:
            parsed = pd.Timestamp(datetime.strptime(text, fmt))
            tag = "iso" if fmt == "%Y-%m-%d" else "reformatted"
            return parsed, tag
        except ValueError:
            continue
    return pd.NaT, "unparseable"


def classify_po_line(row: pd.Series, ref_date: pd.Timestamp = REFERENCE_DATE) -> dict[str, Any]:
    """Classify a cleaned PO line for OTIF, early, partial, and missing-date rules."""
    promised = row["promised_date"]
    actual = row["actual_delivery_date"]
    qty_ord = float(row["qty_ordered"])
    qty_del = float(row["qty_delivered"])

    if pd.isna(actual):
        if promised > ref_date:
            return {
                "delivery_status": "IN_TRANSIT_OPEN",
                "days_variance": np.nan,
                "is_due_for_eval": 0,
                "is_on_time": 0,
                "is_in_full": 0,
                "is_otif": 0,
                "is_early": 0,
                "is_partial": 0,
                "is_missing_delivery_date": 1,
                "data_quality_flag": "OPEN_FUTURE_PO",
            }
        return {
            "delivery_status": "MISSING_OVERDUE",
            "days_variance": np.nan,
            "is_due_for_eval": 1,
            "is_on_time": 0,
            "is_in_full": 0,
            "is_otif": 0,
            "is_early": 0,
            "is_partial": 0,
            "is_missing_delivery_date": 1,
            "data_quality_flag": "MISSING_DELIVERY_DATE_OVERDUE",
        }

    days_var = int((actual - promised).days)
    is_on_time = 1 if days_var <= 0 else 0
    is_early = 1 if days_var < 0 else 0
    is_in_full = 1 if qty_del >= qty_ord else 0
    is_otif = 1 if (is_on_time == 1 and is_in_full == 1) else 0
    is_partial = 1 if qty_del < qty_ord else 0

    if days_var < 0 and is_partial:
        status = "EARLY_PARTIAL"
    elif days_var < 0:
        status = "EARLY_FULL"
    elif days_var == 0 and is_partial:
        status = "ON_TIME_PARTIAL"
    elif days_var == 0:
        status = "ON_TIME_FULL"
    elif days_var > 0 and is_partial:
        status = "LATE_PARTIAL"
    else:
        status = "LATE_FULL"

    dq_flags: list[str] = []
    if days_var < -5:
        dq_flags.append("EARLY_CONGESTION_RISK")
    if qty_del > qty_ord * 1.10:
        dq_flags.append("OVER_DELIVERY_GT10PCT")
    elif qty_del > qty_ord:
        dq_flags.append("SLIGHT_OVER_DELIVERY")
    if is_partial:
        dq_flags.append("PARTIAL_SHIPMENT")

    return {
        "delivery_status": status,
        "days_variance": days_var,
        "is_due_for_eval": 1,
        "is_on_time": is_on_time,
        "is_in_full": is_in_full,
        "is_otif": is_otif,
        "is_early": is_early,
        "is_partial": is_partial,
        "is_missing_delivery_date": 0,
        "data_quality_flag": "|".join(dq_flags) if dq_flags else "CLEAN",
    }


def assign_performance_tier(score: float) -> str:
    """Assign supplier tier based on composite score."""
    if score >= 85.0:
        return "Tier 1 - Strategic"
    if score >= 75.0:
        return "Tier 2 - Preferred"
    if score >= 65.0:
        return "Tier 3 - Conditional"
    return "Tier 4 - At-Risk"


def compute_supplier_scorecard(fact_df: pd.DataFrame, dim_supplier: pd.DataFrame) -> pd.DataFrame:
    """Compute supplier scorecard metrics and rankings from cleaned fact_purchase_orders."""
    due = fact_df[fact_df["is_due_for_eval"] == 1].copy()

    grouped = (
        due.groupby("supplier_id", as_index=False)
        .agg(
            total_due_po_lines=("po_line_id", "count"),
            delivered_po_lines=("is_missing_delivery_date", lambda s: int((s == 0).sum())),
            missing_date_po_lines=("is_missing_delivery_date", "sum"),
            on_time_lines=("is_on_time", "sum"),
            in_full_lines=("is_in_full", "sum"),
            otif_lines=("is_otif", "sum"),
            early_lines=("is_early", "sum"),
            partial_lines=("is_partial", "sum"),
            total_qty_ordered=("qty_ordered", "sum"),
            total_qty_delivered=("qty_delivered", "sum"),
            total_capped_qty_delivered=("capped_qty_delivered", "sum"),
            total_order_value=("order_value", "sum"),
            total_delivered_value=("delivered_value", "sum"),
            avg_days_variance=("days_variance", "mean"),
        )
    )

    open_counts = (
        fact_df[fact_df["is_due_for_eval"] == 0]
        .groupby("supplier_id", as_index=False)
        .agg(open_future_po_lines=("po_line_id", "count"))
    )

    sc = dim_supplier.merge(grouped, on="supplier_id", how="left").merge(open_counts, on="supplier_id", how="left")
    sc["open_future_po_lines"] = sc["open_future_po_lines"].fillna(0).astype(int)

    sc["on_time_rate_pct"] = (sc["on_time_lines"] / sc["total_due_po_lines"] * 100.0).round(2)
    sc["in_full_rate_pct"] = (sc["in_full_lines"] / sc["total_due_po_lines"] * 100.0).round(2)
    sc["otif_rate_pct"] = (sc["otif_lines"] / sc["total_due_po_lines"] * 100.0).round(2)
    sc["fill_rate_pct"] = (sc["total_capped_qty_delivered"] / sc["total_qty_ordered"] * 100.0).round(2)
    sc["early_delivery_rate_pct"] = (sc["early_lines"] / sc["total_due_po_lines"] * 100.0).round(2)
    sc["partial_shipment_rate_pct"] = (sc["partial_lines"] / sc["total_due_po_lines"] * 100.0).round(2)
    sc["missing_date_rate_pct"] = (sc["missing_date_po_lines"] / sc["total_due_po_lines"] * 100.0).round(2)
    sc["avg_days_variance"] = sc["avg_days_variance"].round(2)
    sc["total_order_value"] = sc["total_order_value"].round(2)
    sc["total_delivered_value"] = sc["total_delivered_value"].round(2)

    # Composite Score = 0.50 * OTIF + 0.25 * OnTime + 0.25 * FillRate
    sc["composite_score"] = (
        0.50 * sc["otif_rate_pct"]
        + 0.25 * sc["on_time_rate_pct"]
        + 0.25 * sc["fill_rate_pct"]
    ).round(2)

    sc = sc.sort_values(
        by=["composite_score", "otif_rate_pct", "fill_rate_pct", "avg_days_variance"],
        ascending=[False, False, False, True],
    ).reset_index(drop=True)
    sc["supplier_rank"] = sc.index + 1
    sc["performance_tier"] = sc["composite_score"].apply(assign_performance_tier)
    return sc


def build_dim_date(fact_df: pd.DataFrame) -> pd.DataFrame:
    """Create conformed date dimension covering all dates in the fact table."""
    all_dates = pd.concat(
        [
            fact_df["order_date"].dropna(),
            fact_df["promised_date"].dropna(),
            fact_df["actual_delivery_date"].dropna(),
        ]
    )
    min_d = all_dates.min().normalize()
    max_d = all_dates.max().normalize()
    date_range = pd.date_range(min_d, max_d, freq="D")

    dim_date = pd.DataFrame({"full_date": date_range})
    dim_date["date_key"] = dim_date["full_date"].dt.strftime("%Y%m%d").astype(int)
    dim_date["year_num"] = dim_date["full_date"].dt.year
    dim_date["quarter_num"] = dim_date["full_date"].dt.quarter
    dim_date["month_num"] = dim_date["full_date"].dt.month
    dim_date["month_name"] = dim_date["full_date"].dt.strftime("%b")
    dim_date["year_month"] = dim_date["full_date"].dt.strftime("%Y-%m")
    dim_date["week_of_year"] = dim_date["full_date"].dt.isocalendar().week.astype(int)
    dim_date["full_date"] = dim_date["full_date"].dt.strftime("%Y-%m-%d")

    return dim_date[
        ["date_key", "full_date", "year_num", "quarter_num", "month_num", "month_name", "year_month", "week_of_year"]
    ]


def run_pipeline(project_root: Path) -> dict[str, Any]:
    """Execute full cleaning, star-schema generation, and KPI scoring pipeline."""
    raw_dir = project_root / "data" / "raw"
    proc_dir = project_root / "data" / "processed"
    out_dir = project_root / "outputs"
    proc_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    raw_df = pd.read_csv(raw_dir / "purchase_orders_raw.csv", dtype=str)
    dim_supplier = pd.read_csv(raw_dir / "suppliers_master.csv")
    dim_item = pd.read_csv(raw_dir / "items_master.csv")
    dim_warehouse = pd.read_csv(raw_dir / "warehouses_master.csv")

    dq_metrics: dict[str, Any] = {
        "reference_date": REFERENCE_DATE.strftime("%Y-%m-%d"),
        "raw_row_count": int(len(raw_df)),
    }

    # 1. Supplier name standardization check
    sup_name_map = dict(zip(dim_supplier["supplier_id"], dim_supplier["supplier_name"]))
    raw_names_stripped = raw_df["supplier_name_raw"].fillna("").astype(str)
    canonical_names = raw_df["supplier_id"].map(sup_name_map)
    supplier_name_mismatches = int((raw_names_stripped != canonical_names).sum())
    dq_metrics["supplier_name_standardizations"] = supplier_name_mismatches

    # 2. Deduplication on po_line_id
    dup_mask = raw_df.duplicated(subset=["po_line_id"], keep="first")
    duplicates_removed = int(dup_mask.sum())
    dq_metrics["duplicate_po_lines_removed"] = duplicates_removed
    df = raw_df[~dup_mask].copy()

    # 3. Parse mixed-format dates and track reformatted counts
    reformatted_counts = {"order_date": 0, "promised_date": 0, "actual_delivery_date": 0}
    for col in ("order_date", "promised_date", "actual_delivery_date"):
        parsed_vals = []
        for v in df[col]:
            ts, tag = parse_mixed_date(v)
            parsed_vals.append(ts)
            if tag == "reformatted":
                reformatted_counts[col] += 1
        df[col] = pd.Series(parsed_vals, index=df.index)
    dq_metrics["dates_reformatted"] = reformatted_counts

    # 4. Numeric coercion
    df["qty_ordered"] = pd.to_numeric(df["qty_ordered"], errors="coerce").fillna(0.0)
    df["qty_delivered"] = pd.to_numeric(df["qty_delivered"], errors="coerce")
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce").fillna(0.0)

    # For missing delivery dates, delivered qty should be 0.0
    missing_actual_mask = df["actual_delivery_date"].isna()
    df.loc[missing_actual_mask & df["qty_delivered"].isna(), "qty_delivered"] = 0.0
    df["qty_delivered"] = df["qty_delivered"].fillna(0.0)

    # 5. Quarantine invalid records:
    # - actual_delivery_date < order_date
    # - qty_ordered <= 0 or qty_delivered < 0
    invalid_date_order = df["actual_delivery_date"].notna() & (df["actual_delivery_date"] < df["order_date"])
    invalid_qty = (df["qty_ordered"] <= 0) | (df["qty_delivered"] < 0)
    quarantine_mask = invalid_date_order | invalid_qty

    quarantine_df = df[quarantine_mask].copy()
    quarantine_reasons = []
    for idx, r in quarantine_df.iterrows():
        reasons = []
        if pd.notna(r["actual_delivery_date"]) and r["actual_delivery_date"] < r["order_date"]:
            reasons.append("ACTUAL_BEFORE_ORDER_DATE")
        if r["qty_ordered"] <= 0:
            reasons.append("NON_POSITIVE_QTY_ORDERED")
        if r["qty_delivered"] < 0:
            reasons.append("NEGATIVE_QTY_DELIVERED")
        quarantine_reasons.append("|".join(reasons))
    quarantine_df["quarantine_reason"] = quarantine_reasons
    quarantine_df.to_csv(proc_dir / "quarantined_po_lines.csv", index=False)

    dq_metrics["quarantined_rows"] = int(len(quarantine_df))
    dq_metrics["quarantine_breakdown"] = {
        "actual_before_order_date": int(invalid_date_order.sum()),
        "invalid_quantities": int(invalid_qty.sum()),
    }

    clean_df = df[~quarantine_mask].copy()

    # 6. Apply classification & derived columns
    classifications = clean_df.apply(classify_po_line, axis=1, result_type="expand")
    clean_df = pd.concat([clean_df, classifications], axis=1)

    clean_df["capped_qty_delivered"] = np.minimum(clean_df["qty_delivered"], clean_df["qty_ordered"])
    clean_df["order_value"] = (clean_df["qty_ordered"] * clean_df["unit_price"]).round(2)
    clean_df["delivered_value"] = (clean_df["qty_delivered"] * clean_df["unit_price"]).round(2)

    clean_df["order_date_key"] = clean_df["order_date"].dt.strftime("%Y%m%d").astype(int)
    clean_df["promised_date_key"] = clean_df["promised_date"].dt.strftime("%Y%m%d").astype(int)
    clean_df["actual_date_key"] = clean_df["actual_delivery_date"].apply(
        lambda x: int(x.strftime("%Y%m%d")) if pd.notna(x) else ""
    )

    # 7. Build conformed DIM_DATE before formatting fact dates as ISO strings
    dim_date = build_dim_date(clean_df)

    # Format dates as ISO strings for clean CSV/SQL/Power BI ingestion
    for col in ("order_date", "promised_date", "actual_delivery_date"):
        clean_df[col] = clean_df[col].apply(lambda x: x.strftime("%Y-%m-%d") if pd.notna(x) else "")

    clean_df["days_variance"] = clean_df["days_variance"].apply(lambda x: int(x) if pd.notna(x) else "")
    clean_df["qty_ordered"] = clean_df["qty_ordered"].astype(int)
    clean_df["qty_delivered"] = clean_df["qty_delivered"].astype(int)
    clean_df["capped_qty_delivered"] = clean_df["capped_qty_delivered"].astype(int)

    fact_cols = [
        "po_line_id",
        "po_number",
        "supplier_id",
        "item_id",
        "warehouse_id",
        "order_date_key",
        "promised_date_key",
        "actual_date_key",
        "order_date",
        "promised_date",
        "actual_delivery_date",
        "qty_ordered",
        "qty_delivered",
        "capped_qty_delivered",
        "unit_price",
        "order_value",
        "delivered_value",
        "days_variance",
        "delivery_status",
        "is_due_for_eval",
        "is_on_time",
        "is_in_full",
        "is_otif",
        "is_early",
        "is_partial",
        "is_missing_delivery_date",
        "data_quality_flag",
    ]
    fact_export = clean_df[fact_cols].sort_values(["promised_date", "po_line_id"]).reset_index(drop=True)

    # Save star-schema CSVs
    fact_export.to_csv(proc_dir / "fact_purchase_orders.csv", index=False)
    dim_supplier.to_csv(proc_dir / "dim_supplier.csv", index=False)
    dim_item.to_csv(proc_dir / "dim_item.csv", index=False)
    dim_warehouse.to_csv(proc_dir / "dim_warehouse.csv", index=False)
    dim_date.to_csv(proc_dir / "dim_date.csv", index=False)

    # Re-read numeric view for scoring aggregation
    fact_num = pd.read_csv(proc_dir / "fact_purchase_orders.csv")
    scorecard = compute_supplier_scorecard(fact_num, dim_supplier)
    scorecard.to_csv(out_dir / "supplier_scorecard_python.csv", index=False)

    # Monthly trend export
    due_num = fact_num[fact_num["is_due_for_eval"] == 1].merge(
        dim_date[["date_key", "year_month"]], left_on="promised_date_key", right_on="date_key", how="left"
    ).merge(dim_supplier[["supplier_id", "supplier_name"]], on="supplier_id", how="left")

    monthly = (
        due_num.groupby(["year_month", "supplier_id", "supplier_name"], as_index=False)
        .agg(
            due_lines=("po_line_id", "count"),
            otif_lines=("is_otif", "sum"),
            on_time_lines=("is_on_time", "sum"),
            partial_lines=("is_partial", "sum"),
            early_lines=("is_early", "sum"),
            missing_lines=("is_missing_delivery_date", "sum"),
        )
    )
    monthly["otif_rate_pct"] = (monthly["otif_lines"] / monthly["due_lines"] * 100.0).round(2)
    monthly["on_time_rate_pct"] = (monthly["on_time_lines"] / monthly["due_lines"] * 100.0).round(2)
    monthly.to_csv(out_dir / "monthly_trend_python.csv", index=False)

    # Exception orders export
    exceptions = fact_num[
        (fact_num["is_due_for_eval"] == 1) & ((fact_num["is_otif"] == 0) | (fact_num["is_early"] == 1))
    ].merge(dim_supplier[["supplier_id", "supplier_name"]], on="supplier_id", how="left")
    exceptions.to_csv(out_dir / "exception_orders_python.csv", index=False)

    # Record final DQ metrics
    dq_metrics["cleaned_total_po_lines"] = int(len(fact_num))
    dq_metrics["due_po_lines_evaluated"] = int((fact_num["is_due_for_eval"] == 1).sum())
    dq_metrics["open_future_po_lines_excluded"] = int((fact_num["is_due_for_eval"] == 0).sum())
    due_only = fact_num[fact_num["is_due_for_eval"] == 1]
    dq_metrics["edge_case_counts_due"] = {
        "early_deliveries": int((due_only["is_early"] == 1).sum()),
        "early_gt5_days_congestion": int((due_only["days_variance"] < -5).sum()),
        "missing_delivery_date_overdue": int((due_only["is_missing_delivery_date"] == 1).sum()),
        "partial_shipments": int((due_only["is_partial"] == 1).sum()),
        "on_time_but_partial": int(((due_only["is_on_time"] == 1) & (due_only["is_partial"] == 1)).sum()),
        "over_deliveries": int((due_only["qty_delivered"] > due_only["qty_ordered"]).sum()),
    }

    with (out_dir / "data_quality_metrics.json").open("w", encoding="utf-8") as f:
        json.dump(dq_metrics, f, indent=2)

    return {"dq_metrics": dq_metrics, "scorecard": scorecard}


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    result = run_pipeline(root)
    print("=== Data Quality Summary ===")
    print(json.dumps(result["dq_metrics"], indent=2))
    print("\n=== 5-Supplier Scorecard ===")
    cols = [
        "supplier_rank",
        "supplier_id",
        "supplier_name",
        "total_due_po_lines",
        "on_time_rate_pct",
        "in_full_rate_pct",
        "otif_rate_pct",
        "fill_rate_pct",
        "early_delivery_rate_pct",
        "partial_shipment_rate_pct",
        "missing_date_rate_pct",
        "composite_score",
        "performance_tier",
    ]
    print(result["scorecard"][cols].to_string(index=False))
