import unittest
from copy import deepcopy
from compare_isolated_billing import compare

def evidence(variant,hour):
    start=f"2026-01-01T{hour:02d}:00:00Z";end=f"2026-01-01T{hour+1:02d}:00:00Z"
    return {"start":start,"end":end,"activity":[
        {"statement_id":f"{variant}-{i}-{r}", "warehouse_id":"synthetic-test-wh",
         "tag":f"mj_iso_{variant}_{w}_{r}", "execution_status":"FINISHED",
         "from_result_cache":"false","start_time":start,"end_time":end}
        for i,w in enumerate(("14d","90d","365d")) for r in ("warmup","r1","r2","r3","r4","r5")],
        "billing":[{"record_id":variant,"warehouse_id":"synthetic-test-wh","usage_start_time":start,"usage_end_time":end,
                    "matching_prices":"1","currency_code":"USD","usage_unit":"DBU","usage_quantity":"2" if variant=="raw" else "1","list_price":"0.7"}]}

class Pair(unittest.TestCase):
    def setUp(self):
        self.raw=evidence("raw",8);self.agg=evidence("agg",9);self.wh="synthetic-test-wh"
    def test_independent(self):
        r=compare(self.raw,self.agg,self.wh)
        self.assertEqual(r["list_price_delta_raw_minus_agg_usd"],"0.7")
        self.assertEqual(r["list_price_reduction_percent"],"50.0")
    def test_overlap(self):
        with self.assertRaises(ValueError):compare(self.raw,evidence("agg",8),self.wh)
    def test_warehouse(self):
        self.agg["billing"][0]["warehouse_id"]="other"
        with self.assertRaises(ValueError):compare(self.raw,self.agg,self.wh)
    def test_duplicate_statement(self):
        self.agg["activity"][0]["statement_id"]=self.raw["activity"][0]["statement_id"]
        with self.assertRaises(ValueError):compare(self.raw,self.agg,self.wh)
    def test_duplicate_billing(self):
        self.agg["billing"][0]["record_id"]=self.raw["billing"][0]["record_id"]
        with self.assertRaises(ValueError):compare(self.raw,self.agg,self.wh)
    def test_missing_usage(self):
        self.agg["billing"]=[]
        with self.assertRaises(ValueError):compare(self.raw,self.agg,self.wh)
    def test_cache_hit(self):
        self.agg["activity"][0]["from_result_cache"]="true"
        with self.assertRaises(ValueError):compare(self.raw,self.agg,self.wh)
    def test_unrelated_activity(self):
        self.agg["activity"].append(deepcopy(self.agg["activity"][0]))
        with self.assertRaises(ValueError):compare(self.raw,self.agg,self.wh)

if __name__=="__main__":unittest.main()
