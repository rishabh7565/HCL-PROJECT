"""Unit tests for edge-case KPI logic and Python <-> SQL scorecard parity verification."""

from __future__ import annotations

import sqlite3
import sys
import unittest
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from clean_and_score_po import REFERENCE_DATE, classify_po_line  # noqa: E402


class TestKpiEdgeCases(unittest.TestCase):
    """Verify deterministic handling of early, missing, partial, and open orders."""

    def test_early_delivery_counts_as_ontime_and_otif_if_full(self):
        row = pd.Series({
            "promised_date": pd.Timestamp("2025-07-10"),
            "actual_delivery_date": pd.Timestamp("2025-07-04"),
            "qty_ordered": 100,
            "qty_delivered": 100,
        })
        res = classify_po_line(row, REFERENCE_DATE)
        self.assertEqual(res["days_variance"], -6)
        self.assertEqual(res["is_early"], 1)
        self.assertEqual(res["is_on_time"], 1)
        self.assertEqual(res["is_in_full"], 1)
        self.assertEqual(res["is_otif"], 1)
        self.assertEqual(res["delivery_status"], "EARLY_FULL")
        self.assertIn("EARLY_CONGESTION_RISK", res["data_quality_flag"])

    def test_ontime_partial_shipment_fails_otif(self):
        row = pd.Series({
            "promised_date": pd.Timestamp("2025-08-01"),
            "actual_delivery_date": pd.Timestamp("2025-08-01"),
            "qty_ordered": 100,
            "qty_delivered": 80,
        })
        res = classify_po_line(row, REFERENCE_DATE)
        self.assertEqual(res["is_on_time"], 1)
        self.assertEqual(res["is_partial"], 1)
        self.assertEqual(res["is_in_full"], 0)
        self.assertEqual(res["is_otif"], 0)
        self.assertEqual(res["delivery_status"], "ON_TIME_PARTIAL")

    def test_missing_delivery_date_past_due_penalizes_otif(self):
        row = pd.Series({
            "promised_date": pd.Timestamp("2025-12-20"),
            "actual_delivery_date": pd.NaT,
            "qty_ordered": 50,
            "qty_delivered": 0,
        })
        res = classify_po_line(row, REFERENCE_DATE)
        self.assertEqual(res["is_due_for_eval"], 1)
        self.assertEqual(res["is_missing_delivery_date"], 1)
        self.assertEqual(res["is_on_time"], 0)
        self.assertEqual(res["is_in_full"], 0)
        self.assertEqual(res["is_otif"], 0)
        self.assertEqual(res["delivery_status"], "MISSING_OVERDUE")

    def test_missing_delivery_date_future_is_excluded_from_due_eval(self):
        row = pd.Series({
            "promised_date": pd.Timestamp("2026-01-25"),
            "actual_delivery_date": pd.NaT,
            "qty_ordered": 50,
            "qty_delivered": 0,
        })
        res = classify_po_line(row, REFERENCE_DATE)
        self.assertEqual(res["is_due_for_eval"], 0)
        self.assertEqual(res["delivery_status"], "IN_TRANSIT_OPEN")


class TestSqlScorecardParity(unittest.TestCase):
    """Cross-verify Python scorecard against equivalent SQL aggregation in SQLite."""

    def test_five_supplier_scorecard_exact_parity(self):
        proc_dir = PROJECT_ROOT / "data" / "processed"
        py_sc = pd.read_csv(PROJECT_ROOT / "outputs" / "supplier_scorecard_python.csv")
        self.assertEqual(len(py_sc), 5, "Scorecard must evaluate exactly 5 suppliers")

        conn = sqlite3.connect(":memory:")
        for tbl in ("fact_purchase_orders", "dim_supplier", "dim_item", "dim_warehouse", "dim_date"):
            pd.read_csv(proc_dir / f"{tbl}.csv").to_sql(tbl, conn, index=False)

        sql_query = """
        WITH classified AS (
            SELECT
                f.supplier_id,
                s.supplier_name,
                f.qty_ordered,
                f.qty_delivered,
                MIN(f.qty_delivered, f.qty_ordered) AS capped_qty,
                CASE WHEN f.actual_delivery_date IS NOT NULL
                     THEN JULIANDAY(f.actual_delivery_date) - JULIANDAY(f.promised_date)
                     ELSE NULL END AS days_var,
                CASE WHEN f.actual_delivery_date IS NULL AND f.promised_date > '2026-01-15' THEN 0 ELSE 1 END AS is_due,
                CASE WHEN f.actual_delivery_date IS NOT NULL AND f.actual_delivery_date <= f.promised_date THEN 1 ELSE 0 END AS is_ot,
                CASE WHEN f.actual_delivery_date IS NOT NULL AND f.qty_delivered >= f.qty_ordered THEN 1 ELSE 0 END AS is_if,
                CASE WHEN f.actual_delivery_date IS NOT NULL AND f.actual_delivery_date <= f.promised_date AND f.qty_delivered >= f.qty_ordered THEN 1 ELSE 0 END AS is_otif,
                CASE WHEN f.actual_delivery_date IS NOT NULL AND f.actual_delivery_date < f.promised_date THEN 1 ELSE 0 END AS is_early,
                CASE WHEN f.actual_delivery_date IS NOT NULL AND f.qty_delivered < f.qty_ordered THEN 1 ELSE 0 END AS is_part,
                CASE WHEN f.actual_delivery_date IS NULL THEN 1 ELSE 0 END AS is_miss
            FROM fact_purchase_orders f
            JOIN dim_supplier s ON f.supplier_id = s.supplier_id
        ),
        agg AS (
            SELECT
                supplier_id,
                supplier_name,
                COUNT(*) AS total_due_po_lines,
                ROUND(SUM(is_ot) * 100.0 / COUNT(*), 2) AS on_time_rate_pct,
                ROUND(SUM(is_if) * 100.0 / COUNT(*), 2) AS in_full_rate_pct,
                ROUND(SUM(is_otif) * 100.0 / COUNT(*), 2) AS otif_rate_pct,
                ROUND(SUM(capped_qty) * 100.0 / SUM(qty_ordered), 2) AS fill_rate_pct,
                ROUND(SUM(is_early) * 100.0 / COUNT(*), 2) AS early_delivery_rate_pct,
                ROUND(SUM(is_part) * 100.0 / COUNT(*), 2) AS partial_shipment_rate_pct,
                ROUND(SUM(is_miss) * 100.0 / COUNT(*), 2) AS missing_date_rate_pct,
                ROUND(AVG(days_var), 2) AS avg_days_variance
            FROM classified
            WHERE is_due = 1
            GROUP BY supplier_id, supplier_name
        )
        SELECT
            RANK() OVER (ORDER BY ROUND(0.50*otif_rate_pct + 0.25*on_time_rate_pct + 0.25*fill_rate_pct, 2) DESC) AS supplier_rank,
            *,
            ROUND(0.50*otif_rate_pct + 0.25*on_time_rate_pct + 0.25*fill_rate_pct, 2) AS composite_score
        FROM agg
        ORDER BY supplier_rank;
        """
        sql_sc = pd.read_sql_query(sql_query, conn)
        conn.close()

        merged = py_sc.merge(sql_sc, on="supplier_id", suffixes=("_py", "_sql"))
        self.assertEqual(len(merged), 5)
        for col in [
            "supplier_rank",
            "total_due_po_lines",
            "on_time_rate_pct",
            "in_full_rate_pct",
            "otif_rate_pct",
            "fill_rate_pct",
            "early_delivery_rate_pct",
            "partial_shipment_rate_pct",
            "missing_date_rate_pct",
            "composite_score",
        ]:
            for _, row in merged.iterrows():
                self.assertAlmostEqual(
                    float(row[f"{col}_py"]),
                    float(row[f"{col}_sql"]),
                    places=2,
                    msg=f"Mismatch in {col} for {row['supplier_id']}",
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
