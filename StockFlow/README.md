# StockFlow — Inventory and Order Management System

A beginner-friendly business application for maintaining product records, tracking available stock, recording customer orders and monitoring inventory. It is a local demonstration project, not an authenticated production service.

## Features
- Dashboard: product count, units, inventory value, low-stock alerts, sales totals and recent orders.
- Product CRUD: create, read, update and delete records; search by product name, SKU or category; filter by stock status.
- Order creation: check available stock, record an order and deduct stock in the same database transaction.
- Restock products and set individual reorder thresholds.
- Export product and order records to CSV.
- Validate invalid quantities, blank inputs and duplicate SKUs; preserve order history.

## Technology stack
Python, FastAPI (basic REST endpoints), SQLite, SQL, HTML5, CSS3, JavaScript (Fetch API), Git/GitHub (optional repository hosting).

## Run locally
Install Python 3.10 or later, then open the extracted StockFlow folder in a terminal:

```bash
python -m venv .venv
```
Activate on Windows PowerShell: `.\.venv\Scripts\Activate.ps1` (or use `.venv\Scripts\python.exe` directly if activation is blocked). On macOS/Linux: `source .venv/bin/activate`.

```bash
python -m pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:8000 in a browser. The SQLite database is created automatically with six sample products and no customer orders. API documentation is available at http://127.0.0.1:8000/docs. Stop the server with Ctrl+C. If port 8000 is occupied, run `python -m uvicorn app:app --port 8001` and open the corresponding URL.

## Demo walkthrough
1. Open Products, add a product with a unique SKU, a price of ₹250, stock of 10 and reorder level of 3.
2. Create an order for 8 units. Stock becomes 2, order total is ₹2,000, and a low-stock alert appears.
3. Restock 5 units. The remaining stock becomes 7 and the alert disappears.
4. Try a duplicate SKU, invalid quantity or an order larger than available stock. The application rejects invalid operations.
5. Export the product or order list to CSV.

## How it works
The browser sends JSON requests to the Python API. The API validates the input and uses parameterized SQL to read or change the SQLite database. The frontend fetches the latest records and updates its tables and dashboard. Product and order records are connected by a foreign key. Prices are stored as integer paise to avoid floating-point currency errors. When an order is placed, the stock update and order insertion commit together or roll back together.

### Database schema
- `products`: id (primary key), sku (unique), name, category, price_paise, stock, reorder_level.
- `orders`: id (primary key), product_id (foreign key), customer, product_name, quantity, unit_price_paise, created_at. Product name and unit price are captured at purchase time to preserve history.
- `settings`: initialization marker to prevent demo data from being added again.

### Project structure
```
StockFlow/
  app.py                  API routes, validation and SQL operations
  static/index.html       Page layout
  static/style.css        Responsive styles
  static/app.js           UI logic and API requests
  tests/test_app.py       Automated backend tests
  requirements.txt        Runtime dependencies
  requirements-dev.txt    Test dependencies
  README.md               Setup and documentation
  INTERVIEW.md            Study notes and resume bullet suggestions
```

## Test the application
```bash
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
```
The tests use a temporary database. They cover CRUD, search, duplicate SKU, blank/invalid inputs, order totals, stock deduction, insufficient stock, restocking, deletion protection, historical prices, persistence and initial dashboard state.

## Limitations
This is a single-user local demo. It does not include authentication, roles, payments, tax calculation, order cancellation or multi-product orders. Do not expose it to the public internet without appropriate security controls. Dashboard sales represent recorded order values, not payment confirmations. Demo products are fictional. To reset the demo, stop the server and delete `stockflow.db` (this permanently removes all local records), then restart.
