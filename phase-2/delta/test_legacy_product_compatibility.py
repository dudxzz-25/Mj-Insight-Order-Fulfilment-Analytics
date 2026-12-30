"""Offline cross-check of legacy business results against the Phase 1 reference.

Uses the same prior parity cases and local SQL adapter, not a Spark/Delta rerun.
Set MJ_DEMO_RAW to the exact original synthetic raw folder to include case 23.
Calendar SQL and proprietary Delta storage internals are outside this adapter.
"""
import os
import tempfile
import unittest
from pathlib import Path

from delta_loader import customer_sql, fact_sql, ident, load, product_sql
from native_parity import BASE, canonical_local, cases, load_dw
from test_product_history import LocalSpark


def canonical_adapter(spark, table):
    t = ident(table)
    def rows(q):
        return [tuple(r) for r in spark.sql(q).collect()]
    facts = rows(f"""SELECT sale_id,customer_id,customer_key,product_id,sale_date,channel,quantity,
        unit_price_cents,discount_bps,gross_cents,net_cents,is_deleted,source_seq
        FROM ({fact_sql(t)}) ORDER BY sale_id""")
    facts = [(a,b,c.split("|")[1],*rest) for a,b,c,*rest in facts]
    customers = rows(f"""SELECT customer_id,customer_name,state,effective_from,effective_to,source_seq
        FROM ({customer_sql(t)}) ORDER BY customer_id,effective_from""")
    products = rows(f"""SELECT product_id,product_name,category,source_seq
        FROM ({product_sql(t)}) ORDER BY product_id""")
    events = rows(f"SELECT seq,digest FROM {t} ORDER BY seq")
    batches = rows(f"SELECT batch_start_seq,max(seq),count(*) FROM {t} GROUP BY batch_start_seq ORDER BY batch_start_seq")
    assertions = rows(f"""SELECT customer_id,effective_from,customer_name,state,seq FROM
        (SELECT *,row_number() OVER(PARTITION BY customer_id,effective_from ORDER BY seq DESC) rn
         FROM {t} WHERE kind='customer') WHERE rn=1 ORDER BY customer_id,effective_from""")
    return dict(fact=facts, customer=customers, product=products,
                events=events, batches=batches, assertions=assertions)


class LegacyCompatibility(unittest.TestCase):
    def test_existing_business_cases(self):
        raw = os.environ.get("MJ_DEMO_RAW")
        for name, batches in cases(raw):
            with self.subTest(case=name), tempfile.TemporaryDirectory() as directory:
                spark = LocalSpark()
                try:
                    db = Path(directory) / "reference.db"
                    load_dw.init(db)
                    if name != "full_original_snapshot_and_replay":
                        batches = [BASE] + batches
                    for batch in batches:
                        local_error = native_shape_error = None
                        try:
                            load_dw.load(db, batch)
                        except ValueError as ex:
                            local_error = str(ex)
                        try:
                            load(spark, "ledger", batch)
                        except ValueError as ex:
                            native_shape_error = str(ex)
                        self.assertEqual(bool(local_error), bool(native_shape_error),
                                         (local_error, native_shape_error))
                        reference = canonical_local(db)
                        actual = canonical_adapter(spark, "ledger")
                        for key in actual:
                            self.assertEqual(actual[key], reference[key], (name, key))
                    print(f"LEGACY LOCAL PARITY: {name}: PASS", flush=True)
                finally:
                    spark.db.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
