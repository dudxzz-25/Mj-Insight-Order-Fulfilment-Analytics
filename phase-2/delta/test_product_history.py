"""Product SCD2 regression suite, with a deliberately limited local SQL adapter.

Run offline: python -m unittest discover -s phase-2/delta -v
For actual Spark/Delta execution, call run_native(spark, "approved_catalog.schema").
Local tests run the real loader's preflight and view SQL in SQLite (small dialect
translations and a simulated insert-only MERGE); they are NOT Delta/OCC tests.
"""
import hashlib
import json
import re
import sqlite3
import unittest
import uuid
from datetime import date
from decimal import Decimal, ROUND_HALF_EVEN

from delta_loader import (
    COLUMNS, FIELDS, event_row, fact_sql, ident, initialize, load,
    product_sql, publish_views,
)

TABLE = "ledger"


def customer(seq=1):
    return dict(seq=seq, type="customer", customer_id=7,
                effective_from="2024-01-01", customer_name="Customer", state="SP")


def product(seq=2, category="Tech", effective=None, name="Widget", pid=8):
    e = dict(seq=seq, type="product", product_id=pid, product_name=name,
             category=category)
    if effective is not None:
        e["effective_from"] = effective
    return e


def sale(seq=3, sid=10, on="2025-02-03", pid=8, qty=2):
    return dict(seq=seq, type="sale", op="UPSERT", sale_id=sid,
                customer_id=7, product_id=pid, sale_date=on, channel="Web",
                quantity=qty, unit_price="20.00", discount_pct="0.10")


class LocalRows:
    def __init__(self, rows):
        self.rows = rows

    def take(self, n):
        return self.rows[:n]

    def first(self):
        return self.rows[0]

    def collect(self):
        return self.rows


class LocalIncoming:
    def __init__(self, db, rows):
        self.db, self.rows = db, rows

    def createOrReplaceTempView(self, name):
        self.db.execute("DROP TABLE IF EXISTS " + name)
        self.db.execute("CREATE TEMP TABLE " + name + " (" + FIELDS + ")")
        self.db.executemany(
            "INSERT INTO " + name + " VALUES (" + ",".join("?" for _ in COLUMNS) + ")",
            self.rows,
        )


class LocalSpark:
    """Narrow test-only adapter. No Spark planning or Delta transaction claim."""

    def __init__(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.db.create_function("CONCAT", -1, lambda *args: "".join(map(str, args)))
        self.db.create_function("BROUND", 2, lambda n, d: float(
            Decimal(str(n)).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_EVEN)
        ) if n is not None else None)
        self.merge_count = 0

    def createDataFrame(self, rows, schema):
        assert schema == FIELDS
        return LocalIncoming(self.db, [
            tuple(v.isoformat() if isinstance(v, date) else v for v in row)
            for row in rows
        ])

    def sql(self, query):
        q = query.strip()
        if q.startswith("CREATE TABLE IF NOT EXISTS") and q.endswith(" USING DELTA"):
            # SQLite assertion of uniqueness is a fixture aid, not a Delta constraint.
            q = q.removesuffix(" USING DELTA")
            q = q.replace("seq BIGINT,", "seq BIGINT PRIMARY KEY,", 1)
        elif q.startswith("CREATE OR REPLACE TEMP VIEW "):
            self.db.execute("DROP VIEW IF EXISTS _mj_candidate")
            q = q.replace("CREATE OR REPLACE TEMP VIEW", "CREATE TEMP VIEW", 1)
        elif q.startswith("MERGE INTO "):
            m = re.fullmatch(
                r"MERGE INTO (.+?) AS t USING \((SELECT .*)\) AS s ON t.seq=s.seq WHEN NOT MATCHED THEN INSERT \*",
                q, flags=re.S,
            )
            if m is None:
                raise AssertionError("Unexpected MERGE shape")
            target, select = m.groups()
            self.db.execute(f"INSERT OR IGNORE INTO {target} {select}")
            self.db.commit()
            self.merge_count += 1
            return LocalRows([])
        # Keep the actual query bodies; only adapt Spark-specific scalar syntax.
        q = q.replace(" AS STRING)", " AS TEXT)").replace(
            "CAST('0001-01-01' AS DATE)", "'0001-01-01'"
        ).replace("/10000,0)", "/10000.0,0)")
        cur = self.db.execute(q)
        return LocalRows(cur.fetchall() if cur.description else [])


class ProductScenarios:
    """Same business assertions on the local adapter and an authorized native ledger."""

    def rows(self, sql):
        return [tuple(v.isoformat() if isinstance(v, date) else v for v in row)
                for row in self.spark.sql(sql).collect()]

    def apply(self, *events, **kw):
        return load(self.spark, self.table, list(events), **kw)

    def dim(self):
        return self.rows(f"""SELECT product_key,category,effective_from,effective_to
                          FROM ({product_sql(ident(self.table))}) ORDER BY product_id,effective_from""")

    def facts(self):
        return self.rows(f"""SELECT sale_id,product_key,product_category,net_cents,is_deleted
                          FROM ({fact_sql(ident(self.table))}) ORDER BY sale_id""")

    def ledger(self):
        return self.rows(f"SELECT seq,digest FROM {ident(self.table)} ORDER BY seq")

    def base(self):
        return self.apply(customer(), product(), sale())

    def test_legacy_baseline_and_replay(self):
        self.base()
        before = self.ledger()
        e = product()
        digest = hashlib.sha256(json.dumps(e, sort_keys=True, separators=(",", ":"),
                                          ensure_ascii=False, allow_nan=False).encode()).hexdigest()
        self.assertEqual(before[1], (2, digest))
        self.assertEqual(self.dim(), [("8|0001-01-01", "Tech", "0001-01-01", None)])
        self.assertEqual(self.facts(), [(10, "8|0001-01-01", "Tech", 3600, False)])
        self.assertEqual(self.base()["applied"], 0)
        self.assertEqual(self.ledger(), before)

    def test_boundary_and_late_sale(self):
        self.base()
        self.apply(product(4, "Home", "2025-03-01"),
                   sale(5, 11, "2025-03-01"), sale(6, 12, "2025-02-28"))
        self.assertEqual(self.dim(), [
            ("8|0001-01-01", "Tech", "0001-01-01", "2025-03-01"),
            ("8|2025-03-01", "Home", "2025-03-01", None)])
        self.assertEqual(self.facts(), [
            (10, "8|0001-01-01", "Tech", 3600, False),
            (11, "8|2025-03-01", "Home", 3600, False),
            (12, "8|0001-01-01", "Tech", 3600, False)])
        # One fact per sale, correct historical grouped revenue, unchanged total.
        self.assertEqual(self.rows(f"""SELECT product_category,COUNT(*),SUM(net_cents)
              FROM ({fact_sql(ident(self.table))}) GROUP BY product_category ORDER BY product_category"""),
                         [("Home", 1, 3600), ("Tech", 2, 7200)])

    def test_retroactive_and_same_boundary_correction(self):
        self.base()
        self.apply(product(4, "Home", "2025-04-01"),
                   sale(5, 11, "2025-03-10"), sale(6, 12, "2025-04-10"))
        self.apply(product(7, "Office", "2025-03-01"))
        self.assertEqual([r[2] for r in self.facts()], ["Tech", "Office", "Home"])
        key = self.facts()[1][1]
        self.apply(product(8, "Garden", "2025-03-01"))
        self.assertEqual(self.facts()[1][1:3], (key, "Garden"))
        self.assertEqual(len(self.facts()), 3)

    def test_duplicate_boundary_can_be_restored(self):
        self.base()
        self.apply(product(4, "Tech", "2025-04-01"), sale(5, 11, "2025-04-10"))
        self.assertEqual(len(self.dim()), 1)
        self.apply(product(6, "Home", "2025-03-01"), sale(7, 12, "2025-03-10"))
        self.assertEqual([r[1] for r in self.dim()], ["Tech", "Home", "Tech"])
        self.assertEqual([r[2] for r in self.facts()], ["Tech", "Tech", "Home"])
        self.apply(product(8, "Tech", "2025-03-01"))
        self.assertEqual(len(self.dim()), 1)
        self.assertEqual([r[2] for r in self.facts()], ["Tech", "Tech", "Tech"])

    def test_sale_correction_and_tombstone(self):
        self.base()
        self.apply(product(4, "Home", "2025-03-01"), sale(5, 10, "2025-03-02"))
        self.assertEqual(self.facts(), [(10, "8|2025-03-01", "Home", 3600, False)])
        self.apply(dict(seq=6, type="sale", op="DELETE", sale_id=10))
        self.assertEqual(self.facts(), [(10, "8|2025-03-01", "Home", 3600, True)])
        self.apply(sale(7, 10, "2025-02-02", qty=1))
        self.assertEqual(self.facts(), [(10, "8|0001-01-01", "Tech", 1800, False)])

    def test_product_switch_name_and_future_version(self):
        self.base()
        self.apply(product(4, "Home", "2025-01-01", pid=9),
                   product(5, "Tech", "2025-05-01", name="Renamed"),
                   product(6, "Future", "2099-01-01"),
                   sale(7, 10, "2025-06-01", pid=9),
                   sale(8, 11, "2025-06-01"))
        self.assertEqual([r[1:3] for r in self.facts()], [
            ("9|2025-01-01", "Home"), ("8|2025-05-01", "Tech")])
        self.assertEqual([r[1] for r in self.dim()], ["Tech", "Tech", "Future", "Home"])

    def test_missing_coverage_rejected_and_retry(self):
        self.apply(customer(), product(effective="2025-03-01"))
        before = self.ledger()
        with self.assertRaisesRegex(ValueError, "Missing dimension"):
            self.apply(sale())
        self.assertEqual(self.ledger(), before)
        self.apply(product(3, "Tech", "2025-01-01"), sale(4))
        self.assertEqual(self.facts(), [(10, "8|2025-01-01", "Tech", 3600, False)])

    def test_undated_update_and_invalid_boundary_rejected(self):
        self.base()
        before = self.ledger()
        with self.assertRaisesRegex(ValueError, "requires effective_from"):
            self.apply(product(4, "Home"))
        with self.assertRaises(ValueError):
            self.apply(product(4, "Home", "9999-12-31"))
        with self.assertRaises(ValueError):
            self.apply(product(4, "Home", "not-a-date"))
        self.assertEqual(self.ledger(), before)
        self.apply(product(4, "Home", "2025-03-01"))
        self.assertEqual(self.facts()[0][2], "Tech")

    def test_precommit_failure_and_conflicting_replay(self):
        self.base()
        before = self.ledger()
        change = product(4, "Home", "2025-03-01")
        def fail():
            raise RuntimeError("injected before commit")
        with self.assertRaisesRegex(RuntimeError, "injected"):
            self.apply(change, before_commit=fail)
        self.assertEqual(self.ledger(), before)
        self.assertEqual(self.apply(change)["applied"], 1)
        self.assertEqual(self.apply(change)["applied"], 0)
        with self.assertRaisesRegex(ValueError, "Conflicting replay"):
            self.apply(product(4, "Office", "2025-03-01"))
        self.assertEqual(len(self.ledger()), 4)

    def test_gap_holds_checkpoint_and_batch(self):
        self.base()
        before = self.ledger()
        with self.assertRaisesRegex(ValueError, "CDC sequence gap"):
            self.apply(product(4, "Home", "2025-03-01"), sale(6, 11, "2025-03-02"))
        self.assertEqual(self.ledger(), before)
        self.assertEqual(self.facts()[0][2], "Tech")
        self.assertEqual(self.apply(product(4, "Home", "2025-03-01"),
                                    sale(5, 12, "2025-02-10"),
                                    sale(6, 11, "2025-03-02"))["checkpoint"], 6)


class LocalProductHistory(ProductScenarios, unittest.TestCase):
    def setUp(self):
        self.spark = LocalSpark()
        self.addCleanup(self.spark.db.close)
        self.table = TABLE

    def test_single_writer_assumption_counterexample(self):
        """Model a stale preflight/interleaving, not native Delta concurrency."""
        self.base()
        a = product(4, "Home", "2025-03-01")
        b = product(4, "Office", "2025-03-01")
        def competing_commit():
            # Insert B after A's checks and before A's simulated MERGE. This
            # models the sequential no-op case if the engine does not abort A.
            row = list(event_row(b))
            row[-1] = 4
            self.spark.db.execute("INSERT INTO ledger VALUES (" +
                                  ",".join("?" for _ in COLUMNS) + ")", [
                v.isoformat() if isinstance(v, date) else v for v in row])
            self.spark.db.commit()
        reported = self.apply(a, before_commit=competing_commit)
        self.assertEqual(reported, {"applied": 1, "checkpoint": 4})
        self.assertEqual(self.dim()[-1][1], "Office")
        # A did not actually write Home. A normal retry after B sees the digest
        # conflict. A production writer must be serialized and reconcile.
        with self.assertRaisesRegex(ValueError, "Conflicting replay"):
            self.apply(a)


def run_native(spark, namespace):
    """Execute the same assertions against fresh Delta ledgers; requires authorization."""
    ident(namespace)  # strict namespace validation
    if len(namespace.split(".")) != 2:
        raise ValueError("Provide a dedicated catalog.schema")
    class NativeProductHistory(ProductScenarios, unittest.TestCase):
        def setUp(self):
            self.spark = spark
            self.table = f"{namespace}.mj_product_{uuid.uuid4().hex[:12]}"
            initialize(spark, self.table)
            print("Synthetic ledger:", self.table, flush=True)

        def test_published_views(self):
            self.base()
            self.apply(product(4, "Home", "2025-03-01"), sale(5, 11, "2025-03-01"),
                       product(6, "Future", "2099-01-01"))
            prefix = self.table + "_views"
            publish_views(spark, self.table, prefix)
            current = self.rows(f"SELECT category FROM {ident(prefix+'_product_current')}")
            self.assertEqual(current, [("Home",)])
            joined = self.rows(f"""SELECT f.sale_id,p.category FROM {ident(prefix+'_active_sales')} f
                JOIN {ident(prefix+'_dim_product')} p ON f.product_key=p.product_key
                ORDER BY f.sale_id""")
            self.assertEqual(joined, [(10, "Tech"), (11, "Home")])
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(NativeProductHistory)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():
        raise AssertionError("Native product history regression failed")
    return result


if __name__ == "__main__":
    unittest.main(verbosity=2)
