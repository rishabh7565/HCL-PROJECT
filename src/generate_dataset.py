"""Generate a realistic, messy Purchase Order (PO) dataset for 5 suppliers.

Includes intentional edge cases and raw ERP extract anomalies:
- Early deliveries (including >5 days early warehouse congestion cases)
- Missing delivery dates (both overdue-unclosed and valid future-open orders)
- Partial shipments (both on-time partial and late partial)
- Slight over-deliveries
- Mixed date formats, whitespace/casing inconsistencies in supplier names,
  duplicate PO line extracts, and invalid date/quantity rows for quarantine.
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

REFERENCE_DATE = date(2026, 1, 15)
SEED = 42

SUPPLIERS = [
    {
        "supplier_id": "SUP-001",
        "supplier_name": "Apex Industrial Ltd",
        "variants": ["Apex Industrial Ltd", " apex industrial ltd ", "APEX INDUSTRIAL LTD", "Apex Industrial"],
        "region": "Midwest",
        "category_focus": "Fasteners & Hardware",
        "contract_tier": "Strategic",
        "sla_lead_time_days": 10,
        "p_early": 0.22,
        "p_ontime_exact": 0.68,
        "p_late": 0.08,
        "p_missing_overdue": 0.02,
        "p_partial": 0.03,
        "p_over": 0.02,
    },
    {
        "supplier_id": "SUP-002",
        "supplier_name": "Nova Components Inc",
        "variants": ["Nova Components Inc", "Nova Components", "nova components inc", "Nova Components Inc."],
        "region": "West",
        "category_focus": "Precision Electronics",
        "contract_tier": "Preferred",
        "sla_lead_time_days": 14,
        "p_early": 0.25,
        "p_ontime_exact": 0.58,
        "p_late": 0.14,
        "p_missing_overdue": 0.03,
        "p_partial": 0.07,
        "p_over": 0.02,
    },
    {
        "supplier_id": "SUP-003",
        "supplier_name": "Meridian Logistics Supply",
        "variants": ["Meridian Logistics Supply", "Meridian Logistics", "meridian logistics supply ", "MERIDIAN LOGISTICS"],
        "region": "South",
        "category_focus": "Packaging & Crates",
        "contract_tier": "Standard",
        "sla_lead_time_days": 7,
        "p_early": 0.38,
        "p_ontime_exact": 0.44,
        "p_late": 0.14,
        "p_missing_overdue": 0.04,
        "p_partial": 0.13,
        "p_over": 0.03,
    },
    {
        "supplier_id": "SUP-004",
        "supplier_name": "Crestline Metals Co",
        "variants": ["Crestline Metals Co", "Crestline Metals", "crestline metals co", "CRESTLINE METALS CO"],
        "region": "Northeast",
        "category_focus": "Raw Alloys & Sheet",
        "contract_tier": "Standard",
        "sla_lead_time_days": 12,
        "p_early": 0.15,
        "p_ontime_exact": 0.55,
        "p_late": 0.25,
        "p_missing_overdue": 0.05,
        "p_partial": 0.22,
        "p_over": 0.01,
    },
    {
        "supplier_id": "SUP-005",
        "supplier_name": "Zenith Hydraulics Corp",
        "variants": ["Zenith Hydraulics Corp", "Zenith Hydraulics", " zenith hydraulics corp", "ZENITH HYDRAULICS"],
        "region": "Midwest",
        "category_focus": "Valves & Actuators",
        "contract_tier": "Probation",
        "sla_lead_time_days": 15,
        "p_early": 0.10,
        "p_ontime_exact": 0.45,
        "p_late": 0.34,
        "p_missing_overdue": 0.11,
        "p_partial": 0.18,
        "p_over": 0.01,
    },
]

ITEMS = [
    ("ITM-101", "SKU-FST-01", "M8 Hex Stainless Bolt Box", "Fasteners & Hardware", 45.00),
    ("ITM-102", "SKU-FST-02", "Lock Washer Assembly Pack", "Fasteners & Hardware", 28.50),
    ("ITM-201", "SKU-ELC-01", "24V Industrial Relay Module", "Precision Electronics", 112.00),
    ("ITM-202", "SKU-ELC-02", "Optical Proximity Sensor", "Precision Electronics", 165.00),
    ("ITM-301", "SKU-PKG-01", "Heavy-Duty Corrugated Pallet Box", "Packaging & Crates", 32.00),
    ("ITM-302", "SKU-PKG-02", "Heat-Treated Export Crate", "Packaging & Crates", 78.00),
    ("ITM-401", "SKU-MET-01", "6061 Aluminum Sheet 4x8", "Raw Alloys & Sheet", 240.00),
    ("ITM-402", "SKU-MET-02", "304 Stainless Bar Stock", "Raw Alloys & Sheet", 195.00),
    ("ITM-501", "SKU-HYD-01", "Proportional Solenoid Valve", "Valves & Actuators", 310.00),
    ("ITM-502", "SKU-HYD-02", "Pneumatic Rotary Actuator", "Valves & Actuators", 275.00),
]

WAREHOUSES = [
    ("WH-NORTH", "North Distribution Hub", "Midwest", "Chicago"),
    ("WH-SOUTH", "South Fulfillment Center", "South", "Dallas"),
    ("WH-WEST", "West Coast Receiving", "West", "Phoenix"),
]


def format_messy_date(d: date | None, rng: random.Random) -> str:
    """Format a date with realistic ERP export inconsistencies."""
    if d is None:
        return rng.choice(["", "N/A", "TBD", ""])
    fmt = rng.choices(
        ["%Y-%m-%d", "%d/%m/%Y", "%m-%d-%Y", "%d-%b-%Y"],
        weights=[0.65, 0.15, 0.12, 0.08],
        k=1,
    )[0]
    return d.strftime(fmt)


def generate_raw_dataset(project_root: Path) -> Path:
    """Create raw purchase_orders_raw.csv and reference dimension seeds."""
    rng = random.Random(SEED)
    raw_dir = project_root / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    # Map items by supplier category focus (plus occasional cross-category orders)
    cat_items: dict[str, list[tuple[str, str, str, str, float]]] = {}
    for item in ITEMS:
        cat_items.setdefault(item[3], []).append(item)

    rows: list[dict[str, object]] = []
    start_date = date(2025, 1, 2)
    end_due_date = date(2025, 12, 28)

    # 1. Generate 435 due PO lines (87 per supplier) across FY 2025
    line_seq = 1
    for sup in SUPPLIERS:
        sup_items = cat_items[sup["category_focus"]]
        for _ in range(87):
            po_line_id = f"POL-{line_seq:05d}"
            po_num = f"PO-2025-{1000 + (line_seq // 2):04d}"
            line_seq += 1

            # Spread order dates so promised dates fall throughout 2025
            day_offset = rng.randint(0, (end_due_date - start_date).days)
            order_date = start_date + timedelta(days=day_offset)
            promised_date = order_date + timedelta(days=sup["sla_lead_time_days"] + rng.randint(-1, 3))
            if promised_date > REFERENCE_DATE:
                promised_date = REFERENCE_DATE - timedelta(days=rng.randint(1, 5))

            item = rng.choice(sup_items)
            wh = rng.choice(WAREHOUSES)
            qty_ordered = rng.choice([20, 40, 50, 80, 100, 120, 150, 200, 250])
            unit_price = round(item[4] * rng.uniform(0.96, 1.05), 2)

            # Decide delivery timing category
            outcome = rng.choices(
                ["early", "exact", "late", "missing"],
                weights=[sup["p_early"], sup["p_ontime_exact"], sup["p_late"], sup["p_missing_overdue"]],
                k=1,
            )[0]

            if outcome == "early":
                if sup["supplier_id"] == "SUP-003":
                    early_days = rng.randint(2, 10)  # Meridian often ships way too early
                else:
                    early_days = rng.randint(1, 5)
                actual_date: date | None = max(order_date + timedelta(days=1), promised_date - timedelta(days=early_days))
            elif outcome == "exact":
                actual_date = promised_date
            elif outcome == "late":
                late_days = rng.randint(1, 14) if sup["supplier_id"] != "SUP-005" else rng.randint(2, 22)
                actual_date = min(REFERENCE_DATE, promised_date + timedelta(days=late_days))
                if actual_date <= promised_date:
                    actual_date = promised_date + timedelta(days=1)
            else:
                actual_date = None

            # Decide quantity fulfillment
            if actual_date is None:
                qty_delivered: int | str = ""
                status = rng.choice(["OPEN", "BACKORDERED", "PENDING RECEIPT"])
            else:
                q_roll = rng.random()
                if q_roll < sup["p_partial"]:
                    pct = rng.uniform(0.55, 0.90)
                    qty_delivered = max(1, int(round(qty_ordered * pct)))
                    status = "PARTIAL"
                elif q_roll < sup["p_partial"] + sup["p_over"]:
                    qty_delivered = int(round(qty_ordered * rng.uniform(1.03, 1.08)))
                    status = "DELIVERED"
                else:
                    qty_delivered = qty_ordered
                    status = "DELIVERED"

            # Messy supplier name formatting on ~25% of rows
            raw_sup_name = sup["supplier_name"] if rng.random() > 0.25 else rng.choice(sup["variants"])

            rows.append(
                {
                    "po_line_id": po_line_id,
                    "po_number": po_num,
                    "supplier_id": sup["supplier_id"],
                    "supplier_name_raw": raw_sup_name,
                    "item_id": item[0],
                    "warehouse_id": wh[0],
                    "order_date": format_messy_date(order_date, rng),
                    "promised_date": format_messy_date(promised_date, rng),
                    "actual_delivery_date": format_messy_date(actual_date, rng),
                    "qty_ordered": qty_ordered,
                    "qty_delivered": qty_delivered,
                    "unit_price": unit_price,
                    "po_status_raw": status,
                }
            )

    # 2. Generate 15 valid future/in-transit open PO lines (promised_date > REFERENCE_DATE)
    for idx in range(15):
        sup = SUPPLIERS[idx % len(SUPPLIERS)]
        item = rng.choice(cat_items[sup["category_focus"]])
        wh = rng.choice(WAREHOUSES)
        po_line_id = f"POL-{line_seq:05d}"
        po_num = f"PO-2026-{2000 + idx:04d}"
        line_seq += 1

        order_date = REFERENCE_DATE - timedelta(days=rng.randint(2, 8))
        promised_date = REFERENCE_DATE + timedelta(days=rng.randint(3, 18))
        rows.append(
            {
                "po_line_id": po_line_id,
                "po_number": po_num,
                "supplier_id": sup["supplier_id"],
                "supplier_name_raw": sup["supplier_name"],
                "item_id": item[0],
                "warehouse_id": wh[0],
                "order_date": order_date.strftime("%Y-%m-%d"),
                "promised_date": promised_date.strftime("%Y-%m-%d"),
                "actual_delivery_date": "",
                "qty_ordered": rng.choice([50, 100, 150]),
                "qty_delivered": "",
                "unit_price": item[4],
                "po_status_raw": "IN_TRANSIT",
            }
        )

    # 3. Inject 4 anomalous rows to test quarantine rules (actual_delivery_date < order_date or negative qty)
    anomaly_specs = [
        ("POL-99001", "PO-2025-9901", "SUP-002", "2025-06-15", "2025-06-28", "2025-06-01", 100, 100, "DELIVERED"),  # delivered before ordered
        ("POL-99002", "PO-2025-9902", "SUP-004", "2025-09-10", "2025-09-22", "2025-09-05", 80, 80, "DELIVERED"),   # delivered before ordered
        ("POL-99003", "PO-2025-9903", "SUP-005", "2025-04-04", "2025-04-19", "2025-04-20", 60, -10, "ERROR"),      # negative qty
        ("POL-99004", "PO-2025-9904", "SUP-003", "2025-08-12", "2025-08-19", "2025-08-19", 0, 50, "ERROR"),        # zero ordered qty
    ]
    for pol_id, po_num, sup_id, o_dt, p_dt, a_dt, q_ord, q_del, st in anomaly_specs:
        sup = next(s for s in SUPPLIERS if s["supplier_id"] == sup_id)
        item = cat_items[sup["category_focus"]][0]
        rows.append(
            {
                "po_line_id": pol_id,
                "po_number": po_num,
                "supplier_id": sup_id,
                "supplier_name_raw": sup["supplier_name"],
                "item_id": item[0],
                "warehouse_id": "WH-NORTH",
                "order_date": o_dt,
                "promised_date": p_dt,
                "actual_delivery_date": a_dt,
                "qty_ordered": q_ord,
                "qty_delivered": q_del,
                "unit_price": item[4],
                "po_status_raw": st,
            }
        )

    # 4. Inject 15 duplicate PO line extract rows (re-exported by ERP batch job)
    duplicate_samples = rng.sample(rows[:435], k=15)
    for dup in duplicate_samples:
        dup_copy = dict(dup)
        dup_copy["supplier_name_raw"] = str(dup_copy["supplier_name_raw"]).upper()
        rows.append(dup_copy)

    # Shuffle raw extract rows so order isn't clean
    rng.shuffle(rows)

    raw_csv_path = raw_dir / "purchase_orders_raw.csv"
    fieldnames = [
        "po_line_id",
        "po_number",
        "supplier_id",
        "supplier_name_raw",
        "item_id",
        "warehouse_id",
        "order_date",
        "promised_date",
        "actual_delivery_date",
        "qty_ordered",
        "qty_delivered",
        "unit_price",
        "po_status_raw",
    ]
    with raw_csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    # Write clean reference master CSVs (simulating ERP master tables)
    with (raw_dir / "suppliers_master.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["supplier_id", "supplier_name", "region", "category_focus", "contract_tier", "sla_lead_time_days"])
        for s in SUPPLIERS:
            w.writerow([s["supplier_id"], s["supplier_name"], s["region"], s["category_focus"], s["contract_tier"], s["sla_lead_time_days"]])

    with (raw_dir / "items_master.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["item_id", "sku_code", "item_name", "item_category", "standard_unit_cost"])
        for item in ITEMS:
            w.writerow(item)

    with (raw_dir / "warehouses_master.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["warehouse_id", "warehouse_name", "region", "city"])
        for wh in WAREHOUSES:
            w.writerow(wh)

    return raw_csv_path


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    out = generate_raw_dataset(root)
    print(f"Generated raw PO dataset at: {out}")
