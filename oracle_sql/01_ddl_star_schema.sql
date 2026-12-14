-- ============================================================================
-- File: 01_ddl_star_schema.sql
-- Project: Sales Performance Dashboard (Retail & E-Commerce)
-- Target RDBMS: Oracle Database 19c / 21c / 23ai
-- Purpose: Create Staging, Quarantine, Dimension, and Fact tables + Indexes
-- ============================================================================

-- Clean up existing objects safely (idempotent rerun)
BEGIN
    FOR t IN (
        SELECT table_name FROM user_tables
        WHERE table_name IN (
            'FACT_SALES', 'DIM_DATE', 'DIM_CUSTOMER', 'DIM_PRODUCT',
            'DIM_REGION', 'STG_SALES_RAW', 'ERR_SALES_QUARANTINE'
        )
    ) LOOP
        EXECUTE IMMEDIATE 'DROP TABLE ' || t.table_name || ' CASCADE CONSTRAINTS PURGE';
    END LOOP;
END;
/

-- ----------------------------------------------------------------------------
-- 1. Staging Table (Raw CSV Landing Zone via SQL*Loader / External Table)
-- ----------------------------------------------------------------------------
CREATE TABLE STG_SALES_RAW (
    ROW_ID              VARCHAR2(50),
    ORDER_ID            VARCHAR2(50),
    ORDER_DATE_STR      VARCHAR2(50),
    SHIP_DATE_STR       VARCHAR2(50),
    SHIP_MODE           VARCHAR2(50),
    CUSTOMER_ID         VARCHAR2(50),
    CUSTOMER_NAME       VARCHAR2(150),
    SEGMENT             VARCHAR2(50),
    COUNTRY             VARCHAR2(80),
    CITY                VARCHAR2(100),
    STATE               VARCHAR2(100),
    POSTAL_CODE         VARCHAR2(20),
    REGION              VARCHAR2(50),
    PRODUCT_ID          VARCHAR2(50),
    CATEGORY            VARCHAR2(80),
    SUB_CATEGORY        VARCHAR2(80),
    PRODUCT_NAME        VARCHAR2(255),
    SALES_STR           VARCHAR2(50),
    QUANTITY_STR        VARCHAR2(50),
    DISCOUNT_STR        VARCHAR2(50),
    PROFIT_STR          VARCHAR2(50),
    LOAD_TIMESTAMP      TIMESTAMP DEFAULT SYSTIMESTAMP
);

-- ----------------------------------------------------------------------------
-- 2. Data Quality Quarantine Table (Rejected Rows Audit Log)
-- ----------------------------------------------------------------------------
CREATE TABLE ERR_SALES_QUARANTINE (
    QUARANTINE_ID       NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ROW_ID              VARCHAR2(50),
    ORDER_ID            VARCHAR2(50),
    ORDER_DATE_STR      VARCHAR2(50),
    PRODUCT_ID          VARCHAR2(50),
    REGION              VARCHAR2(50),
    SALES_STR           VARCHAR2(50),
    QUANTITY_STR        VARCHAR2(50),
    REJECTION_REASON    VARCHAR2(100) NOT NULL,
    QUARANTINED_AT      TIMESTAMP DEFAULT SYSTIMESTAMP
);

-- ----------------------------------------------------------------------------
-- 3. Dimension: DIM_DATE (Conformed Calendar Dimension)
-- ----------------------------------------------------------------------------
CREATE TABLE DIM_DATE (
    DATE_KEY            NUMBER(8)     PRIMARY KEY, -- YYYYMMDD surrogate key
    FULL_DATE           DATE          NOT NULL UNIQUE,
    YEAR                NUMBER(4)     NOT NULL,
    QUARTER             NUMBER(1)     NOT NULL CHECK (QUARTER BETWEEN 1 AND 4),
    QUARTER_LABEL       VARCHAR2(10)  NOT NULL,
    MONTH_NUM           NUMBER(2)     NOT NULL CHECK (MONTH_NUM BETWEEN 1 AND 12),
    MONTH_NAME          VARCHAR2(10)  NOT NULL,
    YEAR_MONTH          VARCHAR2(7)   NOT NULL,
    DAY_OF_MONTH        NUMBER(2)     NOT NULL,
    DAY_OF_WEEK         VARCHAR2(10)  NOT NULL,
    IS_WEEKEND          NUMBER(1)     DEFAULT 0 CHECK (IS_WEEKEND IN (0, 1))
);

-- ----------------------------------------------------------------------------
-- 4. Dimension: DIM_CUSTOMER
-- ----------------------------------------------------------------------------
CREATE TABLE DIM_CUSTOMER (
    CUSTOMER_KEY        NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    CUSTOMER_ID         VARCHAR2(30)  NOT NULL UNIQUE,
    CUSTOMER_NAME       VARCHAR2(150) NOT NULL,
    SEGMENT             VARCHAR2(50)  NOT NULL
);

-- ----------------------------------------------------------------------------
-- 5. Dimension: DIM_PRODUCT
-- ----------------------------------------------------------------------------
CREATE TABLE DIM_PRODUCT (
    PRODUCT_KEY         NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    PRODUCT_ID          VARCHAR2(30)  NOT NULL UNIQUE,
    PRODUCT_NAME        VARCHAR2(255) NOT NULL,
    CATEGORY            VARCHAR2(80)  NOT NULL,
    SUB_CATEGORY        VARCHAR2(80)  NOT NULL
);

-- ----------------------------------------------------------------------------
-- 6. Dimension: DIM_REGION (Geography Hierarchy: Region -> State -> City)
-- ----------------------------------------------------------------------------
CREATE TABLE DIM_REGION (
    REGION_KEY          NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    COUNTRY             VARCHAR2(80)  NOT NULL,
    REGION              VARCHAR2(50)  NOT NULL,
    STATE               VARCHAR2(100) NOT NULL,
    CITY                VARCHAR2(100) NOT NULL,
    POSTAL_CODE         VARCHAR2(20)  NOT NULL,
    CONSTRAINT UQ_DIM_REGION_GEO UNIQUE (COUNTRY, REGION, STATE, CITY, POSTAL_CODE)
);

-- ----------------------------------------------------------------------------
-- 7. Fact Table: FACT_SALES (Grain: One Verified Order Line Item)
-- ----------------------------------------------------------------------------
CREATE TABLE FACT_SALES (
    SALES_FACT_ID       NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ROW_ID              NUMBER(10)    NOT NULL,
    ORDER_ID            VARCHAR2(30)  NOT NULL,
    ORDER_DATE_KEY      NUMBER(8)     NOT NULL,
    SHIP_DATE_KEY       NUMBER(8)     NOT NULL,
    CUSTOMER_KEY        NUMBER        NOT NULL,
    PRODUCT_KEY         NUMBER        NOT NULL,
    REGION_KEY          NUMBER        NOT NULL,
    SHIP_MODE           VARCHAR2(50)  NOT NULL,
    SALES               NUMBER(12,4)  NOT NULL CHECK (SALES > 0),
    QUANTITY            NUMBER(10)    NOT NULL CHECK (QUANTITY > 0),
    DISCOUNT            NUMBER(6,4)   DEFAULT 0 CHECK (DISCOUNT BETWEEN 0 AND 1),
    PROFIT              NUMBER(12,4)  NOT NULL,
    PROFIT_MARGIN_PCT   NUMBER(8,2)   NOT NULL,
    SHIP_DAYS           NUMBER(5)     CHECK (SHIP_DAYS >= 0),
    CONSTRAINT FK_FACT_ORDER_DATE FOREIGN KEY (ORDER_DATE_KEY) REFERENCES DIM_DATE(DATE_KEY),
    CONSTRAINT FK_FACT_SHIP_DATE  FOREIGN KEY (SHIP_DATE_KEY)  REFERENCES DIM_DATE(DATE_KEY),
    CONSTRAINT FK_FACT_CUSTOMER   FOREIGN KEY (CUSTOMER_KEY)   REFERENCES DIM_CUSTOMER(CUSTOMER_KEY),
    CONSTRAINT FK_FACT_PRODUCT    FOREIGN KEY (PRODUCT_KEY)    REFERENCES DIM_PRODUCT(PRODUCT_KEY),
    CONSTRAINT FK_FACT_REGION     FOREIGN KEY (REGION_KEY)     REFERENCES DIM_REGION(REGION_KEY),
    CONSTRAINT UQ_FACT_ORDER_LINE UNIQUE (ORDER_ID, PRODUCT_KEY, SALES, QUANTITY, DISCOUNT)
);

-- ----------------------------------------------------------------------------
-- 8. Performance Indexes for BI Slicers & Star Joins
-- ----------------------------------------------------------------------------
CREATE INDEX IDX_FACT_ORDER_DATE ON FACT_SALES (ORDER_DATE_KEY);
CREATE INDEX IDX_FACT_CUSTOMER   ON FACT_SALES (CUSTOMER_KEY);
CREATE INDEX IDX_FACT_PRODUCT    ON FACT_SALES (PRODUCT_KEY);
CREATE INDEX IDX_FACT_REGION     ON FACT_SALES (REGION_KEY);
CREATE INDEX IDX_DIM_PROD_CAT    ON DIM_PRODUCT (CATEGORY, SUB_CATEGORY);
CREATE INDEX IDX_DIM_REG_HIER    ON DIM_REGION (REGION, STATE, CITY);
CREATE INDEX IDX_DIM_DATE_YM     ON DIM_DATE (YEAR, MONTH_NUM, YEAR_MONTH);
