"""Offline tests of the exact payload normalization used by the Delta loader."""
import unittest
from delta_loader import event_row,COLUMNS,ident,customer_sql,fact_sql
def e(**x):
 d=dict(seq=3,type='sale',op='UPSERT',sale_id=10,customer_id=7,product_id=8,sale_date='2025-02-03',channel='Web',quantity=2,unit_price='20.00',discount_pct='0.10');d.update(x);return d
class Contract(unittest.TestCase):
 def test_money(self):
    r=dict(zip(COLUMNS,event_row(e())));self.assertEqual((r['unit_price_cents'],r['discount_bps']),(2000,1000))
 def test_hash_replay(self):self.assertEqual(event_row(e()),event_row(dict(reversed(list(e().items())))))
 def test_change_hash(self):self.assertNotEqual(event_row(e())[2],event_row(e(quantity=3))[2])
 def test_precision(self):
    with self.assertRaises(ValueError):event_row(e(unit_price='0.001'))
 def test_discount(self):
    with self.assertRaises(ValueError):event_row(e(discount_pct='1.1'))
 def test_negative_qty(self):
    with self.assertRaises(ValueError):event_row(e(quantity=-1))
 def test_tombstone(self):self.assertEqual(dict(zip(COLUMNS,event_row(dict(seq=4,type='sale',op='DELETE',sale_id=10))))['op'],'DELETE')
 def test_identifier(self):
    with self.assertRaises(ValueError):ident('a; DROP TABLE x')
 def test_customer(self):
    r=dict(zip(COLUMNS,event_row(dict(seq=1,type='customer',customer_id=7,effective_from='2025-01-01',customer_name='Synthetic',state='SP'))));self.assertEqual(r['state'],'SP')
 def test_sql_as_of(self):
    self.assertIn('LEAD(effective_from)',customer_sql('events'));self.assertIn('u.sale_date<c.effective_to',fact_sql('events'))
if __name__=='__main__':unittest.main(verbosity=2)
