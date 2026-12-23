import unittest
from build_audit import inventory,fixture
class Audit(unittest.TestCase):
 def test_inventory(self):
    a=inventory();self.assertEqual(len(a),55);self.assertEqual(sum(x['usage']=='DIRECT' for x in a),49)
 def test_dependency(self):
    a={r['measure']:r for r in inventory()};self.assertEqual(a['OnTimeShippedQuantity']['usage'],'INDIRECT')
 def test_unused(self):
    a={r['measure'] for r in inventory() if r['usage']=='UNREFERENCED_IN_REPORT'}
    self.assertEqual(a,{'Checks','Open Quantity Rate','Pass Rate','Passed Checks','Validation Status'})
 def test_fixture(self):
    rows=fixture();self.assertEqual(len(rows),207)
    total=next(r for r in rows if r['Scope']=='TOTAL')
    self.assertEqual((total['Order Count'],total['OrderedQuantity'],total['Primary Checks'],total['Supporting Checks']),(200,11000,1000,800))
    self.assertEqual((total['Primary Failed Checks'],total['Supporting Failed Checks']),(0,0))
 def test_all_cells(self):
    direct={r['measure'] for r in inventory() if r['usage']=='DIRECT'}
    self.assertTrue(all(direct<=set(r) for r in fixture()))
if __name__=='__main__':unittest.main(verbosity=2)
