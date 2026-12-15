# Dashboard Guide

## Run
```bash
pip install -r requirements.txt
python python/clean_and_model.py
streamlit run dashboard_preview/app.py
```

Sections: overview (monthly sales/profit, regional share, category and state analysis); product/customer analysis (top products, segments, satisfaction); data quality (audit and row-level flags).

Filters: region, category, customer segment and order month. This version uses local processed CSV and does not connect to Oracle or Power BI.
