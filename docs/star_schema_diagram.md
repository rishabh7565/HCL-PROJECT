# Star Schema Architecture

The analytical data warehouse uses a **Star Schema** centered on `FACT_PURCHASE_ORDERS` (grain: **one purchase order line item** `po_line_id`) joined to four conformed dimensions: `DIM_SUPPLIER`, `DIM_ITEM`, `DIM_WAREHOUSE`, and `DIM_DATE`.

## Entity-Relationship / Star-Schema Diagram

```mermaid
erDiagram
    DIM_SUPPLIER ||--o{ FACT_PURCHASE_ORDERS : "supplies"
    DIM_ITEM ||--o{ FACT_PURCHASE_ORDERS : "ordered_as"
    DIM_WAREHOUSE ||--o{ FACT_PURCHASE_ORDERS : "received_at"
    DIM_DATE ||--o{ FACT_PURCHASE_ORDERS : "order_date"
    DIM_DATE ||--o{ FACT_PURCHASE_ORDERS : "promised_date"
    DIM_DATE ||--o{ FACT_PURCHASE_ORDERS : "actual_delivery_date"

    DIM_SUPPLIER {
        VARCHAR2 supplier_id PK
        VARCHAR2 supplier_name
        VARCHAR2 region
        VARCHAR2 category_focus
        VARCHAR2 contract_tier
        NUMBER sla_lead_time_days
    }

    DIM_ITEM {
        VARCHAR2 item_id PK
        VARCHAR2 sku_code
        VARCHAR2 item_name
        VARCHAR2 item_category
        NUMBER standard_unit_cost
    }

    DIM_WAREHOUSE {
        VARCHAR2 warehouse_id PK
        VARCHAR2 warehouse_name
        VARCHAR2 region
        VARCHAR2 city
    }

    DIM_DATE {
        NUMBER date_key PK
        DATE full_date
        NUMBER year_num
        NUMBER quarter_num
        NUMBER month_num
        VARCHAR2 month_name
        VARCHAR2 year_month
        NUMBER week_of_year
    }

    FACT_PURCHASE_ORDERS {
        VARCHAR2 po_line_id PK
        VARCHAR2 po_number
        VARCHAR2 supplier_id FK
        VARCHAR2 item_id FK
        VARCHAR2 warehouse_id FK
        NUMBER order_date_key FK
        NUMBER promised_date_key FK
        NUMBER actual_date_key FK
        DATE order_date
        DATE promised_date
        DATE actual_delivery_date
        NUMBER qty_ordered
        NUMBER qty_delivered
        NUMBER capped_qty_delivered
        NUMBER unit_price
        NUMBER order_value
        NUMBER delivered_value
        NUMBER days_variance
        VARCHAR2 delivery_status
        NUMBER is_due_for_eval
        NUMBER is_on_time
        NUMBER is_in_full
        NUMBER is_otif
        NUMBER is_early
        NUMBER is_partial
        NUMBER is_missing_delivery_date
        VARCHAR2 data_quality_flag
    }
```

## Design Highlights

1. **Role-Playing `DIM_DATE`**: `FACT_PURCHASE_ORDERS` links `order_date_key`, `promised_date_key`, and `actual_date_key` (nullable when delivery date is missing) to `DIM_DATE`, enabling slicers by promised month/quarter while preserving full auditability.
2. **Pre-Computed & Auditable Flags**: Cleaning pipelines compute `is_due_for_eval`, `is_on_time`, `is_in_full`, `is_otif`, `is_early`, `is_partial`, and `is_missing_delivery_date` cleanly, while Oracle SQL Views and Power BI DAX recompute/verify them directly from the base date and quantity columns.
3. **Capped Quantity Measure**: `capped_qty_delivered = LEAST(qty_delivered, qty_ordered)` prevents occasional over-deliveries from inflating aggregate Fill Rate across other under-delivered POs.

![Star Schema Diagram](star_schema_diagram.png)
