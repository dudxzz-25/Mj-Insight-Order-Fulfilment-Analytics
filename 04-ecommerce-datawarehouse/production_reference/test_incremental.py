"""Local integration tests for the incremental reference loader."""
import sqlite3,tempfile,unittest,os
from unittest.mock import patch
import load_dw
from pathlib import Path
from load_dw import load
from bootstrap_demo import snapshot

def customer(seq=1, effective="2025-01-01",state="SP",cid=7):
    return dict(seq=seq,type="customer",customer_id=cid,customer_name="Synthetic customer",state=state,effective_from=effective)
def product(seq=2):
    return dict(seq=seq,type="product",product_id=8,product_name="Synthetic product",category="Tech")
def sale(seq=3,id=10,date="2025-02-03",qty=2,customer_id=7,discount="0.10"):
    return dict(seq=seq,type="sale",op="UPSERT",sale_id=id,customer_id=customer_id,product_id=8,
        sale_date=date,channel="Web",quantity=qty,unit_price="20.00",discount_pct=discount)
class IncrementalTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.db=Path(self.temp.name)/"test.db"
        self.base=[customer(),product(),sale()]
        load(self.db,self.base)
    def query(self,sql,params=()):
        with sqlite3.connect(self.db) as c:return c.execute(sql,params).fetchall()
    def checkpoint(self):
        return self.query("SELECT last_seq FROM etl_checkpoint")[0][0]
    def state(self,id):
        return self.query("SELECT c.state FROM fact_sales f JOIN dim_customer c USING(customer_key) WHERE sale_id=?",(id,))[0][0]
    def test_idempotent_replay(self):
        before=self.query("SELECT * FROM fact_sales")
        self.assertEqual(load(self.db,self.base)["applied"],0)
        self.assertEqual(before,self.query("SELECT * FROM fact_sales"))
        self.assertEqual(self.query("SELECT COUNT(*) FROM etl_batch"),[(1,)])
    def test_conflicting_replay_rejected(self):
        with self.assertRaisesRegex(ValueError,"Conflicting replay"):
            load(self.db,[sale(qty=9)])
        self.assertEqual(self.checkpoint(),3)
    def test_daily_updates_preserve_keys_and_reconcile(self):
        key=self.query("SELECT sale_key FROM fact_sales")[0][0]
        r=load(self.db,[sale(seq=4,qty=3),sale(seq=5,id=11,date="2025-02-04")])
        self.assertEqual(r["net_cents"],9000)
        self.assertEqual(r["active_facts"],2)
        self.assertEqual(self.query("SELECT sale_key FROM fact_sales WHERE sale_id=10")[0][0],key)
    def test_late_sale_uses_event_date_not_capture_date(self):
        load(self.db,[customer(4,"2025-03-01","RJ"),sale(5,11,"2025-02-10"),sale(6,12,"2025-03-10")])
        self.assertEqual((self.state(10),self.state(11),self.state(12)),("SP","SP","RJ"))
    def test_late_customer_change_repairs_affected_fact_keys(self):
        load(self.db,[sale(4,11,"2025-04-10"),customer(5,"2025-03-01","RJ"),
          customer(6,"2025-02-01","MG")])
        self.assertEqual((self.state(10),self.state(11)),("MG","RJ"))
        self.assertEqual(self.query("SELECT state,effective_from,effective_to FROM dim_customer ORDER BY effective_from"),
            [("SP","2025-01-01","2025-02-01"),("MG","2025-02-01","2025-03-01"),("RJ","2025-03-01",None)])
    def test_same_boundary_correction_preserves_version_key(self):
        load(self.db,[customer(4,"2025-03-01","RJ"),sale(5,11,"2025-03-10")])
        key=self.query("SELECT customer_key FROM fact_sales WHERE sale_id=11")[0][0]
        load(self.db,[customer(6,"2025-03-01","PR")])
        self.assertEqual(self.state(11),"PR")
        self.assertEqual(self.query("SELECT customer_key FROM fact_sales WHERE sale_id=11")[0][0],key)
    def test_delete_excludes_and_reinstatement_reuses_key(self):
        key=self.query("SELECT sale_key FROM fact_sales")[0][0]
        self.assertEqual(load(self.db,[dict(seq=4,type="sale",op="DELETE",sale_id=10)])["net_cents"],0)
        self.assertEqual(load(self.db,[sale(5)])["net_cents"],3600)
        self.assertEqual(self.query("SELECT sale_key FROM fact_sales")[0][0],key)
    def test_gap_rolls_back_batch(self):
        with self.assertRaisesRegex(ValueError,"sequence gap"):
            load(self.db,[sale(4,11),sale(6,12)])
        self.assertEqual(self.checkpoint(),3)
        self.assertEqual(self.query("SELECT COUNT(*) FROM fact_sales"),[(1,)])
    def test_missing_dimension_rolls_back_and_holds_checkpoint(self):
        with self.assertRaisesRegex(ValueError,"Missing or overlapping"):
            load(self.db,[sale(4,11),sale(5,12,customer_id=99)])
        self.assertEqual(self.checkpoint(),3)
        self.assertEqual(self.query("SELECT COUNT(*) FROM fact_sales"),[(1,)])
        with self.assertRaisesRegex(ValueError,"Missing or overlapping"):
            load(self.db,[sale(4,11),sale(5,12,customer_id=99)])
        self.assertEqual(self.checkpoint(),3)
    def test_transient_failure_retries_identical_batch(self):
        events=[sale(4,11),sale(5,12)]
        original=load_dw.sale_event
        def flaky(conn,event):
            if event["seq"]==5: raise RuntimeError("simulated failure")
            return original(conn,event)
        with patch("load_dw.sale_event",side_effect=flaky):
            with self.assertRaises(RuntimeError): load(self.db,events)
        self.assertEqual(self.checkpoint(),3)
        self.assertEqual(self.query("SELECT COUNT(*) FROM fact_sales"),[(1,)])
        self.assertEqual(load(self.db,events)["active_facts"],3)
    def test_calendar_continuous_across_missing_year(self):
        load(self.db,[sale(4,11,"2027-01-01")])
        self.assertEqual(self.query("SELECT COUNT(*) FROM dim_date"),[(1095,)])
    def test_legacy_analytics_view(self):
        self.assertEqual(self.query("SELECT unit_price,discount_pct,gross_amount,net_amount FROM fact_sales_analytics"),
                         [(20.0,0.1,40.0,36.0)])
    def test_invalid_discount_rolls_back(self):
        with self.assertRaisesRegex(ValueError,"Invalid sale"):
            load(self.db,[sale(4,11,discount="1.1")])
        self.assertEqual(self.checkpoint(),3)
    def test_missing_customer_history_before_first_version(self):
        with self.assertRaises(ValueError):load(self.db,[sale(4,11,date="2024-12-31")])
        self.assertEqual(self.checkpoint(),3)
    def test_foreign_keys_and_date_coverage(self):
        self.assertEqual(self.query("PRAGMA foreign_key_check"),[])
        self.assertEqual(self.query("SELECT COUNT(*) FROM dim_date"),[(365,)])
    def test_months_without_sales_present_in_calendar(self):
        self.assertEqual(self.query("SELECT COUNT(DISTINCT month) FROM dim_date"),[(12,)])
    def test_dimension_versions_and_boundary(self):
        load(self.db,[customer(4,"2025-02-03","RJ")])
        self.assertEqual(self.state(10),"RJ")
        self.assertEqual(self.query("SELECT COUNT(*) FROM dim_customer WHERE effective_to IS NULL"),[(1,)])
    def test_unchanged_assertion_does_not_create_version(self):
        load(self.db,[customer(4,"2025-04-01","SP")])
        self.assertEqual(self.query("SELECT COUNT(*) FROM dim_customer"),[(1,)])
        self.assertEqual(self.query("SELECT COUNT(*) FROM customer_assertion"),[(2,)])
        self.assertEqual(self.checkpoint(),4)
    def test_retroactive_event_restores_redundant_boundary(self):
        load(self.db,[customer(4,"2025-04-01","SP"),sale(5,11,"2025-04-10"),customer(6,"2025-03-01","RJ"),sale(7,12,"2025-03-10")])
        self.assertEqual((self.state(10),self.state(11),self.state(12)),("SP","SP","RJ"))
        self.assertEqual(self.query("SELECT state FROM dim_customer ORDER BY effective_from"),[("SP",),("RJ",),("SP",)])
    def test_future_move_not_current(self):
        load(self.db,[customer(4,"2099-01-01","RJ")])
        self.assertEqual(self.query("SELECT state FROM customer_current"),[("SP",)])
        self.assertEqual(self.query("SELECT state FROM dim_customer WHERE effective_to IS NULL"),[("RJ",)])
    def test_same_value_correction_merges_and_rekeys(self):
        load(self.db,[customer(4,"2025-03-01","RJ"),sale(5,11,"2025-03-10"),customer(6,"2025-03-01","SP")])
        self.assertEqual(self.query("SELECT COUNT(*) FROM dim_customer"),[(1,)])
        self.assertEqual(self.state(11),"SP")
        self.assertEqual(self.query("PRAGMA foreign_key_check"),[])
    def test_source_event_and_batch_audit(self):
        load(self.db,[sale(4,11),sale(5,12)])
        self.assertEqual(self.query("SELECT COUNT(*) FROM etl_event"),[(5,)])
        self.assertEqual(self.query("SELECT first_seq,last_seq,events_applied,facts_before,facts_after FROM etl_batch ORDER BY batch_id"),
                         [(1,3,3,0,1),(4,5,2,1,3)])

class OriginalFixtureTests(unittest.TestCase):
    @unittest.skipUnless(os.getenv("MJ_DEMO_RAW"),"Set MJ_DEMO_RAW to original demo CSV directory")
    def test_full_original_snapshot_and_replay(self):
        raw=Path(os.environ["MJ_DEMO_RAW"])
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"fixture.db"
            events=snapshot(raw)
            initial=load(db,events)
            self.assertEqual(initial["active_facts"],1800)
            self.assertEqual(initial["checkpoint"],1940)
            self.assertEqual(load(db,events)["applied"],0)
            with sqlite3.connect(db) as c:
                self.assertEqual(c.execute("SELECT COUNT(*) FROM dim_customer").fetchone()[0],100)
                self.assertEqual(c.execute("SELECT COUNT(*) FROM dim_product").fetchone()[0],40)
                self.assertEqual(c.execute("PRAGMA foreign_key_check").fetchall(),[])
                amounts=c.execute("select count(*),sum(gross_cents),sum(net_cents) from active_sales").fetchone()
                self.assertEqual(amounts,(1800,180473545,169915937))
                print("ORIGINAL FIXTURE:",amounts)

if __name__=="__main__":unittest.main(verbosity=2)
