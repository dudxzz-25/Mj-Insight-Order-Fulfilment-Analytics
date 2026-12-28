import unittest
from check_isolated_billing import verify
START='2026-12-23T18:00:00Z';END='2026-12-23T19:00:00Z'
def rows(variant='raw'):
    return [dict(statement_id=str(i),tag=f'mj_iso_{variant}_{w}_{r}',execution_status='FINISHED',from_result_cache='false',start_time=START,end_time='2026-12-23T18:01:00Z') for i,(w,r) in enumerate((w,r) for w in ('14d','90d','365d') for r in ('warmup','r1','r2','r3','r4','r5'))]
def bill():return [dict(record_id='1',usage_start_time=START,usage_end_time=END,matching_prices='1',currency_code='USD',usage_unit='DBU',usage_quantity='2.5',list_price='0.7')]
class Billing(unittest.TestCase):
 def test_valid(self):self.assertEqual(verify('raw',START,END,rows(),bill())['estimated_interval_list_price_usd'],'1.75')
 def test_shared(self):
    a=rows();a[-1]['tag']='mj_iso_agg_365d_r5'
    with self.assertRaises(ValueError):verify('raw',START,END,a,bill())
 def test_missing(self):
    with self.assertRaises(ValueError):verify('raw',START,END,rows(),[])
 def test_untagged(self):
    a=rows();a[-1]['tag']=''
    with self.assertRaises(ValueError):verify('raw',START,END,a,bill())
 def test_cached(self):
    a=rows();a[-1]['from_result_cache']='true'
    with self.assertRaises(ValueError):verify('raw',START,END,a,bill())
 def test_ambiguous_price(self):
    b=bill();b[0]['matching_prices']='2'
    with self.assertRaises(ValueError):verify('raw',START,END,rows(),b)
 def test_overlap(self):
    b=bill();b[0]['usage_end_time']='2026-12-23T19:15:00Z'
    with self.assertRaises(ValueError):verify('raw',START,END,rows(),b)
if __name__=='__main__':unittest.main()
