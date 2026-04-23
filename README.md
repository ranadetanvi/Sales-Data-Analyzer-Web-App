# Sales Data Analyzer Web App

A full-stack Flask web application where users upload CSV files and instantly get:

- KPI dashboard (Revenue, Orders, Customers)
- Interactive Chart.js charts
- Filters by Month and Category
- Automated insights

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Then open `http://127.0.0.1:5000`.

## Expected CSV columns

The app auto-detects common column names for:

- Revenue: `revenue`, `sales`, `amount`, `total`
- Order ID: `order_id`, `invoice_id`, `transaction_id`
- Customer ID: `customer_id`, `client_id`, `user_id`
- Date: `order_date`, `date`, `transaction_date`
- Category: `category`, `product_category`, `segment`
