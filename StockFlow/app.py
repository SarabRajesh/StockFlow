"""StockFlow: a small inventory and order management application."""
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BASE = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get('STOCKFLOW_DB', BASE / 'stockflow.db'))

@contextmanager
def database():
    """Open a connection, commit changes or roll back on errors, then close."""
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    try:
        with conn:
            yield conn
    finally:
        conn.close()

def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with database() as conn:
        conn.executescript('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY, sku TEXT NOT NULL UNIQUE COLLATE NOCASE,
            name TEXT NOT NULL, category TEXT NOT NULL,
            price_paise INTEGER NOT NULL CHECK(price_paise >= 0),
            stock INTEGER NOT NULL CHECK(stock >= 0),
            reorder_level INTEGER NOT NULL CHECK(reorder_level >= 0)
        );
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY, product_id INTEGER NOT NULL REFERENCES products(id),
            customer TEXT NOT NULL, product_name TEXT NOT NULL,
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            unit_price_paise INTEGER NOT NULL CHECK(unit_price_paise >= 0),
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT);
        ''')
        # Seed only once; deleting products later will not restore them on restart.
        conn.execute('BEGIN IMMEDIATE')
        if not conn.execute("SELECT 1 FROM settings WHERE key='initialized'").fetchone():
            conn.executemany('INSERT INTO products(sku,name,category,price_paise,stock,reorder_level) VALUES(?,?,?,?,?,?)', [
                ('EL-101','Wireless Mouse','Electronics',79900,28,10),
                ('EL-102','USB-C Cable','Electronics',29900,7,10),
                ('ST-201','A5 Notebook','Stationery',14900,54,15),
                ('ST-202','Desk Organizer','Stationery',44900,4,8),
                ('AC-301','Laptop Sleeve','Accessories',99900,16,5),
                ('AC-302','Water Bottle','Accessories',39900,0,5),
            ])
            conn.execute("INSERT INTO settings VALUES('initialized','yes')")

class ProductInput(BaseModel):
    sku: str = Field(min_length=1, max_length=30)
    name: str = Field(min_length=1, max_length=100)
    category: str = Field(min_length=1, max_length=60)
    price_paise: int = Field(ge=0, le=100_000_000, strict=True)
    stock: int = Field(ge=0, le=1_000_000, strict=True)
    reorder_level: int = Field(ge=0, le=1_000_000, strict=True)

class OrderInput(BaseModel):
    product_id: int = Field(gt=0, strict=True)
    customer: str = Field(min_length=1, max_length=100)
    quantity: int = Field(gt=0, le=1_000_000, strict=True)

class RestockInput(BaseModel):
    quantity: int = Field(gt=0, le=1_000_000, strict=True)

def clean(value):
    value = value.strip()
    if not value:
        raise HTTPException(400, 'Text fields cannot be blank.')
    return value

def product_values(p):
    return (clean(p.sku).upper(), clean(p.name), clean(p.category), p.price_paise, p.stock, p.reorder_level)

app = FastAPI(title='StockFlow API', version='1.0')
init_db()
app.mount('/static', StaticFiles(directory=BASE / 'static'), name='static')

@app.get('/', include_in_schema=False)
def home():
    return FileResponse(BASE / 'static' / 'index.html')

@app.get('/api/products')
def list_products(q: str = Query('', max_length=100)):
    term = f'%{q.strip()}%'
    with database() as conn:
        return [dict(row) for row in conn.execute('''SELECT * FROM products
        WHERE name LIKE ? OR sku LIKE ? OR category LIKE ? ORDER BY id DESC''', (term,term,term))]

@app.post('/api/products', status_code=201)
def add_product(p: ProductInput):
    try:
        with database() as conn:
            result = conn.execute('INSERT INTO products(sku,name,category,price_paise,stock,reorder_level) VALUES(?,?,?,?,?,?)', product_values(p))
            return {'id': result.lastrowid, 'message': 'Product added.'}
    except sqlite3.IntegrityError:
        raise HTTPException(409, 'A product with this SKU already exists.')

@app.put('/api/products/{product_id}')
def edit_product(product_id: int, p: ProductInput):
    try:
        with database() as conn:
            result = conn.execute('UPDATE products SET sku=?,name=?,category=?,price_paise=?,stock=?,reorder_level=? WHERE id=?', (*product_values(p),product_id))
            if not result.rowcount:
                raise HTTPException(404, 'Product not found.')
            return {'message': 'Product updated.'}
    except sqlite3.IntegrityError:
        raise HTTPException(409, 'A product with this SKU already exists.')

@app.delete('/api/products/{product_id}')
def delete_product(product_id: int):
    try:
        with database() as conn:
            result = conn.execute('DELETE FROM products WHERE id=?', (product_id,))
            if not result.rowcount:
                raise HTTPException(404, 'Product not found.')
            return {'message': 'Product deleted.'}
    except sqlite3.IntegrityError:
        raise HTTPException(409, 'Cannot delete a product with order history.')

@app.post('/api/products/{product_id}/restock')
def restock(product_id: int, p: RestockInput):
    with database() as conn:
        result = conn.execute('UPDATE products SET stock=stock+? WHERE id=? AND stock+?<=1000000', (p.quantity,product_id,p.quantity))
        if not result.rowcount:
            if not conn.execute('SELECT id FROM products WHERE id=?',(product_id,)).fetchone():
                raise HTTPException(404, 'Product not found.')
            raise HTTPException(400, 'Stock limit exceeded.')
        return {'message': 'Stock replenished.'}

@app.get('/api/orders')
def list_orders():
    with database() as conn:
        return [dict(row) for row in conn.execute('SELECT *, quantity*unit_price_paise AS total_paise FROM orders ORDER BY id DESC')]

@app.post('/api/orders', status_code=201)
def create_order(order: OrderInput):
    customer = clean(order.customer)
    with database() as conn:
        # A write transaction prevents two simultaneous orders from overselling.
        conn.execute('BEGIN IMMEDIATE')
        product = conn.execute('SELECT * FROM products WHERE id=?', (order.product_id,)).fetchone()
        if not product:
            raise HTTPException(404, 'Product not found.')
        if product['stock'] < order.quantity:
            raise HTTPException(400, f"Insufficient stock. Available: {product['stock']}.")
        conn.execute('UPDATE products SET stock=stock-? WHERE id=?', (order.quantity,order.product_id))
        result = conn.execute('INSERT INTO orders(product_id,customer,product_name,quantity,unit_price_paise,created_at) VALUES(?,?,?,?,?,?)', (order.product_id,customer,product['name'],order.quantity,product['price_paise'],datetime.now(timezone.utc).isoformat()))
        return {'id': result.lastrowid, 'message': 'Order placed successfully.'}

@app.get('/api/dashboard')
def dashboard():
    with database() as conn:
        stats = dict(conn.execute('''SELECT COUNT(*) AS products, COALESCE(SUM(stock),0) AS units,
            COALESCE(SUM(stock<=reorder_level),0) AS low_stock,
            COALESCE(SUM(price_paise*stock),0) AS inventory_value_paise FROM products''').fetchone())
        stats.update(dict(conn.execute('SELECT COUNT(*) AS orders, COALESCE(SUM(quantity*unit_price_paise),0) AS sales_paise FROM orders').fetchone()))
        stats['alerts'] = [dict(row) for row in conn.execute('SELECT * FROM products WHERE stock<=reorder_level ORDER BY stock,id')]
        stats['categories'] = [dict(row) for row in conn.execute('SELECT category, SUM(stock) AS units FROM products GROUP BY category ORDER BY units DESC')]
        stats['recent_orders'] = [dict(row) for row in conn.execute('SELECT *, quantity*unit_price_paise AS total_paise FROM orders ORDER BY id DESC LIMIT 5')]
        return stats

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='127.0.0.1', port=8000)
