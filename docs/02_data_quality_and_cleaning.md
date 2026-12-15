# Data Quality and Cleaning

1. Validate the expected 24-column schema.
2. Remove exact duplicate rows (61 in the source file).
3. Standardize region variants (Sth → South, Nort → North) and gender labels (M/F).
4. Parse dates and numeric fields.
5. Retain anomalous values with quality flags.

After duplicate removal: 140 missing age values, 6 age values outside 0–100, 70 missing discount values, 6 discounts outside 0–1, and 105 missing delivery dates. Repeated transaction IDs mean they are not unique row identifiers.
