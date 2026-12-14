import os
import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient

# Import against a temporary database, not the demo database.
TEMP = tempfile.TemporaryDirectory()
os.environ['STOCKFLOW_DB'] = str(Path(TEMP.name) / 'test.db')
import app

class StockFlowTests(unittest.TestCase):
    def setUp(self):
        app.DB_PATH.unlink(missing_ok=True)
        app.init_db()
        self.client = TestClient(app.app)
        self.product = {'sku':'TEST-1','name':'Pen','category':'Stationery','price_paise':1250,'stock':10,'reorder_level':3}
    def add(self):
        r=self.client.post('/api/products',json=self.product)
        self.assertEqual(r.status_code,201)
        return r.json()['id']
    def get(self,id):
        return next(p for p in self.client.get('/api/products').json() if p['id']==id)
    def order(self,id,quantity=2):
        return self.client.post('/api/orders',json={'product_id':id,'customer':'Demo Customer','quantity':quantity})
    def test_dashboard_seed(self):
        self.assertEqual(self.client.get('/api/dashboard').json()['products'],6)
        self.assertEqual(self.client.get('/').status_code,200)
    def test_add_search_edit_delete(self):
        id=self.add()
        self.assertEqual(self.client.get('/api/products?q=TEST-1').json()[0]['id'],id)
        self.assertEqual(self.client.put(f'/api/products/{id}',json={**self.product,'name':'Blue Pen'}).status_code,200)
        self.assertEqual(self.get(id)['name'],'Blue Pen')
        self.assertEqual(self.client.delete(f'/api/products/{id}').status_code,200)
        self.assertEqual(self.client.get('/api/products?q=TEST-1').json(),[])
    def test_duplicate_sku(self):
        self.add();self.assertEqual(self.client.post('/api/products',json={**self.product,'sku':'test-1'}).status_code,409)
    def test_invalid_stock(self):
        for value in [-1,1.5]:
            self.assertEqual(self.client.post('/api/products',json={**self.product,'stock':value}).status_code,422)
    def test_blank_name(self):
        self.assertEqual(self.client.post('/api/products',json={**self.product,'name':'   '}).status_code,400)
    def test_order_reduces_stock_and_totals(self):
        id=self.add();self.assertEqual(self.order(id).status_code,201)
        self.assertEqual(self.get(id)['stock'],8)
        self.assertEqual(self.client.get('/api/orders').json()[0]['total_paise'],2500)
        self.assertEqual(self.client.get('/api/dashboard').json()['sales_paise'],2500)
    def test_insufficient_stock(self):
        id=self.add();self.assertEqual(self.order(id,11).status_code,400)
        self.assertEqual(self.get(id)['stock'],10)
        self.assertEqual(self.client.get('/api/orders').json(),[])
    def test_low_stock_and_restock(self):
        id=self.add();self.assertEqual(self.order(id,8).status_code,201)
        self.assertIn(id,[p['id'] for p in self.client.get('/api/dashboard').json()['alerts']])
        self.assertEqual(self.client.post(f'/api/products/{id}/restock',json={'quantity':5}).status_code,200)
        self.assertEqual(self.get(id)['stock'],7)
        self.assertNotIn(id,[p['id'] for p in self.client.get('/api/dashboard').json()['alerts']])
    def test_delete_order_history_protected(self):
        id=self.add();self.order(id)
        self.assertEqual(self.client.delete(f'/api/products/{id}').status_code,409)
    def test_invalid_order(self):
        id=self.add();self.assertEqual(self.order(id,0).status_code,422)
        self.assertEqual(self.order(9999).status_code,404)
    def test_order_price_history(self):
        id=self.add();self.order(id)
        self.client.put(f'/api/products/{id}',json={**self.product,'price_paise':2000,'stock':8})
        self.assertEqual(self.client.get('/api/orders').json()[0]['total_paise'],2500)
    def test_data_persistence(self):
        id=self.add();app.init_db();self.assertEqual(self.get(id)['name'],'Pen')

if __name__=='__main__': unittest.main()
