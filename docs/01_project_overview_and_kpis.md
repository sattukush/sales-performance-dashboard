# Retail Sales Performance Dashboard

## Objective
Analyze the supplied retail transactions to understand sales, profit, product category, customer segment, regional performance and customer satisfaction.

## KPI definitions
- Total Sales: sum of Sales.
- Total Profit: sum of Profit.
- Profit Margin (%): total profit / total sales × 100.
- Transactions: distinct Transaction_ID count.
- Customers: distinct Customer_ID count.
- Units Sold: sum of Quantity.

## Dataset facts
7,084 source rows, 24 columns; 7,023 rows after removing 61 exact duplicates; 7,000 distinct transaction IDs; 1,576 customers; 25 products; 5 categories; order dates 2023-01-01 to 2024-12-31.

Transaction_ID is not a unique row key. Do not confuse row count with transaction count. Anomalous age/discount values and missing delivery dates are flagged.
