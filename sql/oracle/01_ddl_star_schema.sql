-- ============================================================================
-- 01_ddl_star_schema.sql
-- Oracle Database DDL for Supplier Delivery Performance Star Schema
-- ============================================================================

-- Drop tables in dependency order if re-running cleanly
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE fact_purchase_orders CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN NULL;
END;
/
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE dim_supplier CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN NULL;
END;
/
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE dim_item CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN NULL;
END;
/
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE dim_warehouse CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN NULL;
END;
/
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE dim_date CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN NULL;
END;
/

-- ----------------------------------------------------------------------------
-- Dimension: DIM_SUPPLIER
-- ----------------------------------------------------------------------------
CREATE TABLE dim_supplier (
    supplier_id         VARCHAR2(20)  NOT NULL,
    supplier_name       VARCHAR2(120) NOT NULL,
    region              VARCHAR2(50)  NOT NULL,
    category_focus      VARCHAR2(80)  NOT NULL,
    contract_tier       VARCHAR2(30)  NOT NULL,
    sla_lead_time_days  NUMBER(4)     NOT NULL,
    CONSTRAINT pk_dim_supplier PRIMARY KEY (supplier_id),
    CONSTRAINT chk_sup_sla_pos CHECK (sla_lead_time_days > 0)
);

COMMENT ON TABLE dim_supplier IS 'Conformed supplier master dimension (5 strategic suppliers).';

-- ----------------------------------------------------------------------------
-- Dimension: DIM_ITEM
-- ----------------------------------------------------------------------------
CREATE TABLE dim_item (
    item_id             VARCHAR2(20)  NOT NULL,
    sku_code            VARCHAR2(30)  NOT NULL,
    item_name           VARCHAR2(120) NOT NULL,
    item_category       VARCHAR2(80)  NOT NULL,
    standard_unit_cost  NUMBER(12,2)  NOT NULL,
    CONSTRAINT pk_dim_item PRIMARY KEY (item_id),
    CONSTRAINT uq_dim_item_sku UNIQUE (sku_code),
    CONSTRAINT chk_item_cost_nonneg CHECK (standard_unit_cost >= 0)
);

COMMENT ON TABLE dim_item IS 'Material/item master dimension.';

-- ----------------------------------------------------------------------------
-- Dimension: DIM_WAREHOUSE
-- ----------------------------------------------------------------------------
CREATE TABLE dim_warehouse (
    warehouse_id        VARCHAR2(20)  NOT NULL,
    warehouse_name      VARCHAR2(100) NOT NULL,
    region              VARCHAR2(50)  NOT NULL,
    city                VARCHAR2(60)  NOT NULL,
    CONSTRAINT pk_dim_warehouse PRIMARY KEY (warehouse_id)
);

COMMENT ON TABLE dim_warehouse IS 'Receiving warehouse dimension.';

-- ----------------------------------------------------------------------------
-- Dimension: DIM_DATE (Role-playing calendar dimension)
-- ----------------------------------------------------------------------------
CREATE TABLE dim_date (
    date_key            NUMBER(8)     NOT NULL,
    full_date           DATE          NOT NULL,
    year_num            NUMBER(4)     NOT NULL,
    quarter_num         NUMBER(1)     NOT NULL,
    month_num           NUMBER(2)     NOT NULL,
    month_name          VARCHAR2(10)  NOT NULL,
    year_month          CHAR(7)       NOT NULL,
    week_of_year        NUMBER(2)     NOT NULL,
    CONSTRAINT pk_dim_date PRIMARY KEY (date_key),
    CONSTRAINT uq_dim_date_full UNIQUE (full_date),
    CONSTRAINT chk_dim_date_qtr CHECK (quarter_num BETWEEN 1 AND 4),
    CONSTRAINT chk_dim_date_mo CHECK (month_num BETWEEN 1 AND 12)
);

COMMENT ON TABLE dim_date IS 'Calendar dimension supporting order, promised, and actual delivery date keys.';

-- ----------------------------------------------------------------------------
-- Fact: FACT_PURCHASE_ORDERS (Grain: 1 Purchase Order Line)
-- ----------------------------------------------------------------------------
CREATE TABLE fact_purchase_orders (
    po_line_id                VARCHAR2(20)  NOT NULL,
    po_number                 VARCHAR2(30)  NOT NULL,
    supplier_id               VARCHAR2(20)  NOT NULL,
    item_id                   VARCHAR2(20)  NOT NULL,
    warehouse_id              VARCHAR2(20)  NOT NULL,
    order_date_key            NUMBER(8)     NOT NULL,
    promised_date_key         NUMBER(8)     NOT NULL,
    actual_date_key           NUMBER(8)         NULL,
    order_date                DATE          NOT NULL,
    promised_date             DATE          NOT NULL,
    actual_delivery_date      DATE              NULL,
    qty_ordered               NUMBER(12,2)  NOT NULL,
    qty_delivered             NUMBER(12,2)  DEFAULT 0 NOT NULL,
    capped_qty_delivered      NUMBER(12,2)  DEFAULT 0 NOT NULL,
    unit_price                NUMBER(12,2)  NOT NULL,
    order_value               NUMBER(14,2)  NOT NULL,
    delivered_value           NUMBER(14,2)  NOT NULL,
    days_variance             NUMBER(6)         NULL,
    delivery_status           VARCHAR2(30)  NOT NULL,
    is_due_for_eval           NUMBER(1)     NOT NULL,
    is_on_time                NUMBER(1)     NOT NULL,
    is_in_full                NUMBER(1)     NOT NULL,
    is_otif                   NUMBER(1)     NOT NULL,
    is_early                  NUMBER(1)     NOT NULL,
    is_partial                NUMBER(1)     NOT NULL,
    is_missing_delivery_date  NUMBER(1)     NOT NULL,
    data_quality_flag         VARCHAR2(120) NOT NULL,
    CONSTRAINT pk_fact_po PRIMARY KEY (po_line_id),
    CONSTRAINT fk_fact_po_supplier  FOREIGN KEY (supplier_id)       REFERENCES dim_supplier(supplier_id),
    CONSTRAINT fk_fact_po_item      FOREIGN KEY (item_id)           REFERENCES dim_item(item_id),
    CONSTRAINT fk_fact_po_warehouse FOREIGN KEY (warehouse_id)      REFERENCES dim_warehouse(warehouse_id),
    CONSTRAINT fk_fact_po_order_dt  FOREIGN KEY (order_date_key)    REFERENCES dim_date(date_key),
    CONSTRAINT fk_fact_po_prom_dt   FOREIGN KEY (promised_date_key) REFERENCES dim_date(date_key),
    CONSTRAINT fk_fact_po_act_dt    FOREIGN KEY (actual_date_key)   REFERENCES dim_date(date_key),
    CONSTRAINT chk_fact_qty_ord_pos CHECK (qty_ordered > 0),
    CONSTRAINT chk_fact_qty_del_nn  CHECK (qty_delivered >= 0),
    CONSTRAINT chk_fact_flags_bin   CHECK (
        is_due_for_eval IN (0, 1) AND
        is_on_time IN (0, 1) AND
        is_in_full IN (0, 1) AND
        is_otif IN (0, 1) AND
        is_early IN (0, 1) AND
        is_partial IN (0, 1) AND
        is_missing_delivery_date IN (0, 1)
    )
);

CREATE INDEX idx_fact_po_supplier   ON fact_purchase_orders (supplier_id, is_due_for_eval);
CREATE INDEX idx_fact_po_prom_date  ON fact_purchase_orders (promised_date_key);
CREATE INDEX idx_fact_po_status     ON fact_purchase_orders (delivery_status);

COMMENT ON TABLE fact_purchase_orders IS 'Cleaned PO line-level delivery performance fact table.';
