-- ============================================================================
-- File: 02_load_data.ctl
-- Purpose: SQL*Loader control file to bulk-load raw Superstore CSV into STG_SALES_RAW
-- Usage: sqlldr userid=user/pass@db control=02_load_data.ctl log=load.log bad=load.bad
-- ============================================================================
OPTIONS (SKIP=1, ERRORS=1000, DIRECT=FALSE)
LOAD DATA
CHARACTERSET WE8MSWIN1252
INFILE '../data/raw/superstore_sales_raw.csv'
BADFILE 'stg_sales_raw.bad'
DISCARDFILE 'stg_sales_raw.dsc'
TRUNCATE
INTO TABLE STG_SALES_RAW
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    ROW_ID          CHAR(50) "TRIM(:ROW_ID)",
    ORDER_ID        CHAR(50) "TRIM(:ORDER_ID)",
    ORDER_DATE_STR  CHAR(50) "TRIM(:ORDER_DATE_STR)",
    SHIP_DATE_STR   CHAR(50) "TRIM(:SHIP_DATE_STR)",
    SHIP_MODE       CHAR(50) "TRIM(:SHIP_MODE)",
    CUSTOMER_ID     CHAR(50) "TRIM(:CUSTOMER_ID)",
    CUSTOMER_NAME   CHAR(150) "TRIM(:CUSTOMER_NAME)",
    SEGMENT         CHAR(50) "TRIM(:SEGMENT)",
    COUNTRY         CHAR(80) "TRIM(:COUNTRY)",
    CITY            CHAR(100) "TRIM(:CITY)",
    STATE           CHAR(100) "TRIM(:STATE)",
    POSTAL_CODE     CHAR(20) "TRIM(:POSTAL_CODE)",
    REGION          CHAR(50) "TRIM(:REGION)",
    PRODUCT_ID      CHAR(50) "TRIM(:PRODUCT_ID)",
    CATEGORY        CHAR(80) "TRIM(:CATEGORY)",
    SUB_CATEGORY    CHAR(80) "TRIM(:SUB_CATEGORY)",
    PRODUCT_NAME    CHAR(255) "TRIM(:PRODUCT_NAME)",
    SALES_STR       CHAR(50) "TRIM(:SALES_STR)",
    QUANTITY_STR    CHAR(50) "TRIM(:QUANTITY_STR)",
    DISCOUNT_STR    CHAR(50) "TRIM(:DISCOUNT_STR)",
    PROFIT_STR      CHAR(50) "TRIM(:PROFIT_STR)"
)
