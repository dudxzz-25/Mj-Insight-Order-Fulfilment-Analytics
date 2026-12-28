import copy,unittest
from historical_repair import plan

def fixture(changes=None):
    return {'database':'SyntheticModel','table':'fSales','retention_start':'2024-01-01','incremental_start':'2025-10-01','retention_end':'2026-01-01',
            'partitions':[{'name':'Historic2024','start':'2024-01-01','end':'2025-01-01'},
                          {'name':'Historic2025','start':'2025-01-01','end':'2025-10-01'},
                          {'name':'CurrentQ4','start':'2025-10-01','end':'2026-01-01'}],
            'changes':[] if changes is None else changes}
def change(op,b=None,a=None,i='1'):return {'change_id':i,'operation':op,'before_date':b,'after_date':a}
class Cases(unittest.TestCase):
 def test_no_changes(self):self.assertEqual(plan(fixture())['status'],'NO_CHANGES')
 def test_closed_update(self):
    r=plan(fixture([change('UPDATE','2024-02-01','2024-02-01')]))
    self.assertTrue(r['affected_partitions'][0]['contains_closed_change'])
    self.assertFalse(r['proposed_tmsl']['refresh']['applyRefreshPolicy'])
 def test_cross_partition(self):
    r=plan(fixture([change('UPDATE','2025-09-30','2025-10-01')]))
    self.assertEqual({p['partition'] for p in r['affected_partitions']},{'Historic2025','CurrentQ4'})
 def test_delete(self):
    self.assertEqual(plan(fixture([change('DELETE','2024-09-07')]))['affected_partitions'][0]['partition'],'Historic2024')
 def test_insert(self):
    self.assertEqual(plan(fixture([change('INSERT',a='2025-10-01')]))['affected_partitions'][0]['partition'],'CurrentQ4')
 def test_outside(self):
    r=plan(fixture([change('UPDATE','2023-12-31','2025-10-01')]))
    self.assertEqual(r['status'],'BLOCKED_OUTSIDE_RETENTION');self.assertIsNone(r['proposed_tmsl'])
 def test_duplicate(self):
    d=fixture([change('INSERT',a='2025-10-01'),change('INSERT',a='2025-10-01')])
    with self.assertRaises(ValueError):plan(d)
 def test_missing_before(self):
    with self.assertRaises(ValueError):plan(fixture([change('UPDATE',a='2025-10-01')]))
 def test_gap(self):
    d=fixture();d['partitions'][1]['start']='2025-01-02'
    with self.assertRaises(ValueError):plan(d)
 def test_overlap(self):
    d=fixture();d['partitions'][1]['start']='2024-12-31'
    with self.assertRaises(ValueError):plan(d)
 def test_merged_mapping(self):
    r=plan(fixture([change('UPDATE','2024-02-01','2024-11-01')]))
    self.assertEqual(len(r['affected_partitions']),1)
if __name__=='__main__':unittest.main()
