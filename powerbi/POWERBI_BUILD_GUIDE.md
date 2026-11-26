# Power BI Dashboard Build Guide (`.pbix`)

> **Environment Note:** Power BI Desktop is a Windows GUI application (not installed on the build host), so `.pbix` binary files cannot be compiled headlessly without Power BI Desktop. All star-schema tables, Power Query M scripts, DAX measures, and theme JSON are pre-built below so you can open Power BI Desktop and save `SupplierDeliveryPerformance.pbix` in under 5 minutes. A live browser-runnable dashboard mirror is also available at [`dashboard/index.html`](../dashboard/index.html).

---

## 1. Load Data & Star Schema Model

1. Open **Power BI Desktop** -> **Home -> Transform data -> Manage Parameters -> New Parameter**:
   - Name: `ProjectRoot`, Type: `Text`, Value: `<repo_path>\data\processed\`
2. Use the 5 queries in [`PowerQuery_M_Transformations.pq`](PowerQuery_M_Transformations.pq) to load:
   - `fact_purchase_orders`
   - `dim_supplier`
   - `dim_item`
   - `dim_warehouse`
   - `dim_date`
3. In **Model view**, verify relationships (`1:*`, single cross-filter direction):
   - `dim_supplier[supplier_id]` -> `fact_purchase_orders[supplier_id]` (Active)
   - `dim_item[item_id]` -> `fact_purchase_orders[item_id]` (Active)
   - `dim_warehouse[warehouse_id]` -> `fact_purchase_orders[warehouse_id]` (Active)
   - `dim_date[date_key]` -> `fact_purchase_orders[promised_date_key]` (Active)
   - `dim_date[date_key]` -> `fact_purchase_orders[order_date_key]` (Inactive)
   - `dim_date[date_key]` -> `fact_purchase_orders[actual_date_key]` (Inactive)
4. Apply theme: **View -> Browse for themes -> [`SupplierTheme.json`](SupplierTheme.json)**.
5. Create a `_Measures` table (**Home -> Enter Data**) and paste all measures from [`DAX_Measures.dax`](DAX_Measures.dax).

---

## 2. Dashboard Pages, Slicers & Drill-Down Configuration

### Page 1: Executive Supplier Scorecard & Ranking
- **Top Slicers (Horizontal Dropdowns/Tiles)**:
  - `dim_supplier[supplier_name]`
  - `dim_warehouse[warehouse_name]`
  - `dim_item[item_category]`
  - `dim_date[year_month]` (with hierarchy `year_num` -> `quarter_num` -> `month_name`)
  - `fact_purchase_orders[delivery_status]`
- **KPI Cards**: `OTIF Rate %`, `On-Time Rate %`, `In-Full Rate %`, `Fill Rate %`, `Due PO Lines`, `At-Risk Order Value`
- **Visual 1 (Matrix / Table)**: Supplier Ranking Scorecard (`supplier_rank`, `supplier_name`, `Due PO Lines`, `On-Time Rate %`, `In-Full Rate %`, `OTIF Rate %`, `Fill Rate %`, `Early Delivery Rate %`, `Partial Shipment Rate %`, `Missing Delivery Date Rate %`, `Composite Supplier Score`, `Performance Tier`). Enable conditional color formatting on `OTIF Rate %` and `Composite Supplier Score`.
- **Visual 2 (Clustered Bar Chart with Drill-Down)**: Axis hierarchy `dim_supplier[supplier_name]` -> `dim_item[item_name]`; Values: `OTIF Rate %`, `On-Time Rate %`, `Composite Supplier Score`.
- **Visual 3 (Line Chart with Drill-Down)**: Axis hierarchy `dim_date[quarter_num]` -> `dim_date[year_month]`; Legend: `dim_supplier[supplier_name]`; Values: `OTIF Rate %`.

### Page 2: Edge-Case Diagnostics & Exception Drill-Through
- **100% Stacked Bar Chart**: `dim_supplier[supplier_name]` vs `fact_purchase_orders[delivery_status]` (visualizes Early Congestion, On-Time Partial, Late, and Missing Overdue proportions).
- **Clustered Column Chart**: `dim_warehouse[warehouse_name]` -> `dim_item[item_category]` drill-down showing `Early Delivery Rate %`, `Partial Shipment Rate %`, `Missing Delivery Date Rate %`.
- **Detail Table + Drill-Through Target** (enable Drill-through on `supplier_name` and `delivery_status`): `po_line_id`, `po_number`, `supplier_name`, `warehouse_name`, `item_name`, `promised_date`, `actual_delivery_date`, `qty_ordered`, `qty_delivered`, `days_variance`, `delivery_status`, `data_quality_flag`.
