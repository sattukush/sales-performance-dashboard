-- ============================================================================
-- File: 05_reconciliation_checks.sql
-- Purpose: Reconcile Row Counts and Total Sales across Staging, Quarantine, Fact & Views
-- Acceptance Criteria: Total Sales variance <= 0.1%, 0 orphan keys, 0 negative sales
-- ============================================================================

-- 1. Cross-Layer Row Count & Total Sales Reconciliation
WITH STG_VALID AS (
    SELECT
        COUNT(*) AS STG_VALID_ROWS,
        ROUND(SUM(TO_NUMBER(SALES_STR)), 4) AS STG_VALID_SALES
    FROM STG_SALES_RAW
    WHERE ORDER_ID IS NOT NULL
      AND VALIDATE_CONVERSION(SALES_STR AS NUMBER) = 1
      AND TO_NUMBER(SALES_STR) > 0
),
FACT_AGG AS (
    SELECT
        COUNT(*) AS FACT_ROWS,
        ROUND(SUM(SALES), 4) AS FACT_SALES
    FROM FACT_SALES
),
QUARANTINE_AGG AS (
    SELECT COUNT(*) AS QUARANTINED_ROWS FROM ERR_SALES_QUARANTINE
),
VIEW_AGG AS (
    SELECT SUM(MONTHLY_SALES) AS VIEW_MONTHLY_SALES FROM VW_MONTHLY_SALES_TREND
)
SELECT
    s.STG_VALID_ROWS,
    q.QUARANTINED_ROWS,
    f.FACT_ROWS,
    s.STG_VALID_SALES,
    f.FACT_SALES,
    v.VIEW_MONTHLY_SALES,
    ROUND(ABS(f.FACT_SALES - s.STG_VALID_SALES), 4) AS ABS_VARIANCE,
    ROUND(ABS(f.FACT_SALES - s.STG_VALID_SALES) / NULLIF(s.STG_VALID_SALES, 0) * 100, 6) AS PCT_VARIANCE,
    CASE
        WHEN ABS(f.FACT_SALES - s.STG_VALID_SALES) / NULLIF(s.STG_VALID_SALES, 0) * 100 <= 0.1
        THEN 'PASS (<= 0.1%)'
        ELSE 'FAIL (> 0.1%)'
    END AS RECONCILIATION_STATUS
FROM STG_VALID s
CROSS JOIN FACT_AGG f
CROSS JOIN QUARANTINE_AGG q
CROSS JOIN VIEW_AGG v;

-- 2. Negative Amount & Invalid Quantity Audit (Must return 0 rows)
SELECT COUNT(*) AS INVALID_SALES_OR_QTY_ROWS
FROM FACT_SALES
WHERE SALES <= 0 OR QUANTITY <= 0 OR DISCOUNT < 0 OR DISCOUNT > 1;

-- 3. Business-Key Duplicate Audit (Must return 0 rows)
SELECT ORDER_ID, PRODUCT_KEY, SALES, QUANTITY, COUNT(*) AS OCCURRENCES
FROM FACT_SALES
GROUP BY ORDER_ID, PRODUCT_KEY, SALES, QUANTITY
HAVING COUNT(*) > 1;

-- 4. Quarantine Breakdown by Rejection Reason
SELECT REJECTION_REASON, COUNT(*) AS ROW_COUNT
FROM ERR_SALES_QUARANTINE
GROUP BY REJECTION_REASON
ORDER BY ROW_COUNT DESC;
