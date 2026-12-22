import unittest
from migration_audit import load_old,load_new,audit,metric_rows,totals

class MigrationTests(unittest.TestCase):
    def setUp(self):
        self.old,self.new=load_old(),load_new()
        self.addCleanup(self.old.close);self.addCleanup(self.new.close)
    def failed(self):
        return [r for r in audit(self.old,self.new) if r[-1]=="FAIL"]
    def test_clean_migration(self):
        self.assertEqual(self.failed(),[])
    def test_date_boundary_error(self):
        self.new.execute("UPDATE delivery SET received_day=20261221 WHERE event_no='ERP:SHP-0001'")
        self.assertTrue(any(r[0]=="metric" and r[1]=="ORD-0001" for r in self.failed()))
    def test_compensating_quantity_errors(self):
        # Errors preserve the global shipped total, but change order-level records.
        self.new.execute("UPDATE delivery SET received_qty=received_qty+1 WHERE event_no='ERP:SHP-0001'")
        self.new.execute("UPDATE delivery SET received_qty=received_qty-1 WHERE event_no='ERP:SHP-0002'")
        self.assertEqual(totals(metric_rows(self.old))["ShippedQuantity"],totals(metric_rows(self.new))["ShippedQuantity"])
        self.assertTrue(any(r[0]=="metric" and r[3]!=r[4] for r in self.failed()))
    def test_missing_return(self):
        self.new.execute("DELETE FROM return_event WHERE event_no='ERP:RET-0001'")
        self.assertTrue(any(r[0]=="key" and r[1]=="Returns" for r in self.failed()))
    def test_duplicate_in_wrong_grain_view(self):
        self.new.executescript("ALTER TABLE delivery RENAME TO temp_delivery; DROP VIEW Shipments; CREATE VIEW Shipments AS SELECT substr(event_no,5) ShipmentID,substr(item_no,5) LineID,printf('%04d-%02d-%02d',received_day/10000,received_day/100%100,received_day%100) DeliveredDate,received_qty Quantity FROM temp_delivery UNION ALL SELECT substr(event_no,5),substr(item_no,5),printf('%04d-%02d-%02d',received_day/10000,received_day/100%100,received_day%100),received_qty FROM temp_delivery WHERE event_no='ERP:SHP-0001';")
        self.assertTrue(any(r[0]=="key" and r[2]=="duplicates" for r in self.failed()))
    def test_customer_mapping_error(self):
        self.new.execute("UPDATE sales_header SET account_no='ERP:CUST-999' WHERE order_no='ERP:ORD-0001'")
        self.assertTrue(any(r[0]=="field" and r[2]=="CustomerID" for r in self.failed()))
if __name__=="__main__":unittest.main(verbosity=2)
