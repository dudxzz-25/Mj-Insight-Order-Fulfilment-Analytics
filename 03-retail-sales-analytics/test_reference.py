import csv,json,unittest
from decimal import Decimal as D
from pathlib import Path
from compare_store_month import REFERENCE,parse,compare
class RetailReferenceTests(unittest.TestCase):
    def setUp(self):self.r=parse(REFERENCE)
    def test_key_coverage(self):
        self.assertEqual(len(self.r),288)
        self.assertEqual(len({k[0] for k in self.r}),12)
        self.assertEqual(len({k[1] for k in self.r}),24)
    def test_annual_totals(self):
        self.assertEqual(sum(v[0] for k,v in self.r.items() if k[1].startswith("2024")),D("10540302.3270"))
        self.assertEqual(sum(v[0] for k,v in self.r.items() if k[1].startswith("2025")),D("12682263.6160"))
    def test_target_total(self):
        self.assertEqual(sum(v[1] for v in self.r.values()),D("22564455.84"))
    def test_exact_and_wrong_amount(self):
        self.assertTrue(all(r[-1] for r in compare(self.r,self.r)))
        wrong=dict(self.r);key=next(iter(wrong));v=wrong[key];wrong[key]=(v[0]+1,v[1])
        self.assertEqual(sum(not r[-1] for r in compare(self.r,wrong)),1)
    def test_missing_store_month(self):
        wrong=dict(self.r);wrong.pop(next(iter(wrong)))
        with self.assertRaises(ValueError):compare(self.r,wrong)
    def test_duplicates(self):
        with REFERENCE.with_name("duplicate_rows.csv").open(newline="") as f:rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),56)
        self.assertEqual(sum(x["ReferenceExcludedCopy"]=="True" for x in rows),28)
if __name__=="__main__":unittest.main(verbosity=2)
