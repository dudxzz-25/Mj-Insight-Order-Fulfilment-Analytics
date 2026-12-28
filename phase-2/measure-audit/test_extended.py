import unittest
from build_audit import fixture,inventory,verified_native

class Extended(unittest.TestCase):
 def test_native_evidence_hashes(self):
    self.assertTrue(verified_native())
 def test_complete_inventory(self):
    names={m['measure'] for m in inventory()}
    self.assertEqual(len(names),55)
    rows=fixture(True)
    self.assertEqual(len(rows),515)
    self.assertEqual(len({(r['Scope'],r['Key']) for r in rows}),515)
    self.assertTrue(all(names<=r.keys() for r in rows))
 def test_additive_cross_filters(self):
    rows=fixture(True);total=next(r for r in rows if r['Scope']=='TOTAL')
    for scope in ['FAMILY','SCENARIO','CUSTOMER','SCENARIO_CUSTOMER','FAMILY_CUSTOMER','ORDER']:
        group=[r for r in rows if r['Scope']==scope]
        for key in ['Order Count','OrderedQuantity','ShippedQuantity','OnTimeShippedQuantity','Checks','Passed Checks','Failed Checks']:
            self.assertEqual(sum(r[key] for r in group),total[key],(scope,key))
        for row in group:
            self.assertLessEqual(row['OnTimeShippedQuantity'],row['ShippedQuantity'])
            self.assertEqual(row['Checks'],9*row['Order Count'])
            self.assertEqual(row['Passed Checks'],row['Checks']-row['Failed Checks'])
            self.assertTrue(row['Open Quantity Rate'] is None if not row['Net Commitment'] else abs(row['Open Quantity Rate']-row['OpenQuantity']/row['Net Commitment'])<1e-12)
if __name__=='__main__':unittest.main()
