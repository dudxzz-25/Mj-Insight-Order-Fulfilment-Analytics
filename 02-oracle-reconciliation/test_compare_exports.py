"""Fail-closed regression tests for comparison, including the QA-discovered defect."""
import csv,io,tempfile,unittest
from pathlib import Path
from compare_exports import load,compare,FIXTURE

class ComparatorTests(unittest.TestCase):
    def setUp(self):
        self.baseline=load(FIXTURE)
    def check(self,a,b):
        return compare(a,b,set(self.baseline),"test",csv.writer(io.StringIO()),csv.writer(io.StringIO()))
    def mutate(self,field,value,duplicate=False):
        with FIXTURE.open(newline="") as f: rows=list(csv.DictReader(f))
        rows[0][field]=value
        if duplicate:rows.append(rows[0])
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"input.csv"
            with p.open("w",newline="") as f:
                w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
            return load(p)
    def test_identical(self):self.assertEqual(self.check(self.baseline,self.baseline),0)
    def test_wrong_scenario(self):self.assertEqual(self.check(self.baseline,self.mutate("Scenario","wrong_case")),1)
    def test_wrong_quantity(self):self.assertEqual(self.check(self.baseline,self.mutate("OrderedQuantity","11")),1)
    def test_fractional_integer(self):
        with self.assertRaises(ValueError):self.mutate("OrderedQuantity","10.000000001")
    def test_blank_ratio_mismatch(self):
        self.assertEqual(self.check(self.baseline,self.mutate("FillRate","")),1)
    def test_dupe_key(self):
        with self.assertRaisesRegex(ValueError,"duplicate"):self.mutate("Scenario","on_time_full",True)
    def test_missing_key(self):
        other=dict(self.baseline);other.pop(next(iter(other)))
        with self.assertRaisesRegex(ValueError,"missing or extra"):self.check(self.baseline,other)
    def test_out_of_range(self):
        with self.assertRaises(ValueError):self.mutate("FillRate","1.01")
if __name__=="__main__":unittest.main(verbosity=2)
