"""Demonstration of a CDC-driven, transactional, idempotent dimensional load.

Source contract: a single durable, contiguous sequence of immutable full-image events.
The adapter for an actual ERP/CDC log is intentionally outside this local prototype.
"""
import argparse
import hashlib
import json
import sqlite3
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_EVEN
from pathlib import Path

SCHEMA = Path(__file__).with_name("schema.sql")
STREAM = "sales_cdc"

def day(value):
    return date.fromisoformat(value).isoformat()

def text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Required text missing")
    return value.strip()

def integer(value):
    if isinstance(value, bool) or Decimal(str(value)) != int(value):
        raise ValueError(f"Expected integer, got {value}")
    return int(value)

def fixed(value, scale):
    raw = Decimal(str(value)) * scale
    if not raw.is_finite() or raw != raw.to_integral_value():
        raise ValueError(f"Invalid precision: {value}")
    return int(raw)

def payload_hash(event):
    return hashlib.sha256(json.dumps(event, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False, allow_nan=False).encode()).hexdigest()

def init(db):
    with sqlite3.connect(db) as conn:
        # An older demo database did not preserve redundant assertions. Rebuild it
        # from the original immutable stream rather than guessing lost history.
        tables={r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "dim_customer" in tables and "customer_assertion" not in tables:
            raise ValueError("Legacy reference schema: replay the original events into a fresh database")
        conn.executescript(SCHEMA.read_text())

def ensure_date(conn, sale_date):
    d = date.fromisoformat(sale_date)
    # Keep a complete continuous calendar between the earliest and latest years.
    low, high = conn.execute("SELECT MIN(year),MAX(year) FROM dim_date").fetchone()
    if low is None or d.year < low or d.year > high:
        start = min(low or d.year,d.year)
        stop = max(high or d.year,d.year)
        cursor = date(start,1,1)
        end = date(stop+1,1,1)
        days = []
        while cursor < end:
            days.append((int(cursor.strftime("%Y%m%d")),cursor.isoformat(),cursor.year,
                         (cursor.month-1)//3+1,cursor.month,cursor.strftime("%B"),cursor.day,cursor.weekday()))
            cursor += timedelta(days=1)
        conn.executemany("INSERT OR IGNORE INTO dim_date VALUES (?,?,?,?,?,?,?,?)",days)
    return int(d.strftime("%Y%m%d"))

def customer_key(conn, customer_id, sale_date):
    rows = conn.execute("""SELECT customer_key FROM dim_customer
      WHERE customer_id=? AND effective_from<=? AND (effective_to IS NULL OR effective_to>?)""",
      (customer_id,sale_date,sale_date)).fetchall()
    if len(rows) != 1:
        raise ValueError(f"Missing or overlapping customer history: {customer_id} at {sale_date}")
    return rows[0][0]

def customer_event(conn, e):
    cid = integer(e["customer_id"])
    effective = day(e["effective_from"])
    if effective >= "9999-12-31": raise ValueError("Unsupported effective boundary")
    name, state = text(e["customer_name"]), text(e["state"])
    old_facts = conn.execute("""SELECT f.sale_id,d.full_date FROM fact_sales f
      JOIN dim_customer c ON c.customer_key=f.customer_key
      JOIN dim_date d ON d.date_key=f.date_key WHERE c.customer_id=?""",(cid,)).fetchall()
    # Preserve assertions, even repeated attributes: a later retroactive correction
    # may make an apparently redundant boundary important. Only materialize changes.
    conn.execute("""INSERT INTO customer_assertion VALUES (?,?,?,?,?)
      ON CONFLICT(customer_id,effective_from) DO UPDATE SET
      customer_name=excluded.customer_name,state=excluded.state,source_seq=excluded.source_seq""",
      (cid,effective,name,state,e["seq"]))
    assertions=conn.execute("""SELECT effective_from,customer_name,state,source_seq
      FROM customer_assertion WHERE customer_id=? ORDER BY effective_from""",(cid,)).fetchall()
    desired=[]
    for row in assertions:
        if not desired or row[1:3]!=desired[-1][1:3]:
            desired.append(row)
    existing=dict(conn.execute("SELECT effective_from,customer_key FROM dim_customer WHERE customer_id=?",(cid,)))
    # Temporarily close existing open version(s) inside the uncommitted transaction.
    conn.execute("""UPDATE dim_customer SET effective_to=date(effective_from,'+1 day')
      WHERE customer_id=? AND effective_to IS NULL""",(cid,))
    materialized=[]
    for i,(start,n,st,seq) in enumerate(desired):
        end=desired[i+1][0] if i+1<len(desired) else None
        if start in existing:
            key=existing.pop(start)
            conn.execute("UPDATE dim_customer SET customer_name=?,state=?,effective_to=?,source_seq=? WHERE customer_key=?",
                         (n,st,end,seq,key))
        else:
            cur=conn.execute("""INSERT INTO dim_customer(customer_id,customer_name,state,effective_from,effective_to,source_seq)
              VALUES (?,?,?,?,?,?)""",(cid,n,st,start,end,seq))
            key=cur.lastrowid
        materialized.append((start,end,key))
    # Resolve directly against the desired intervals, not obsolete versions.
    for sale_id,sale_date in old_facts:
        keys=[key for start,end,key in materialized if start<=sale_date and (end is None or sale_date<end)]
        if len(keys)!=1: raise ValueError(f"Missing or overlapping customer history: {cid} at {sale_date}")
        conn.execute("UPDATE fact_sales SET customer_key=? WHERE sale_id=? AND customer_key<>?",(keys[0],sale_id,keys[0]))
    for key in existing.values():
        conn.execute("DELETE FROM dim_customer WHERE customer_key=?",(key,))

def product_event(conn,e):
    conn.execute("""INSERT INTO dim_product(product_id,product_name,category,source_seq) VALUES (?,?,?,?)
      ON CONFLICT(product_id) DO UPDATE SET product_name=excluded.product_name,
      category=excluded.category,source_seq=excluded.source_seq""",
      (integer(e["product_id"]),text(e["product_name"]),text(e["category"]),e["seq"]))

def sale_event(conn,e):
    sale_id = integer(e["sale_id"])
    if e["op"] == "DELETE":
        cur=conn.execute("UPDATE fact_sales SET is_deleted=1,source_seq=? WHERE sale_id=?",(e["seq"],sale_id))
        if cur.rowcount!=1:
            raise ValueError(f"Delete before known full image: {sale_id}")
        return
    if e["op"] != "UPSERT":
        raise ValueError("Unsupported sale operation")
    cid=integer(e["customer_id"])
    sale_date=day(e["sale_date"])
    ck=customer_key(conn,cid,sale_date)
    pk=conn.execute("SELECT product_key FROM dim_product WHERE product_id=?",(integer(e["product_id"]),)).fetchone()
    if not pk: raise ValueError("Missing product")
    chan=text(e["channel"])
    conn.execute("INSERT OR IGNORE INTO dim_channel(channel) VALUES (?)",(chan,))
    ch=conn.execute("SELECT channel_key FROM dim_channel WHERE channel=?",(chan,)).fetchone()[0]
    dk=ensure_date(conn,sale_date)
    qty=integer(e["quantity"]); price=fixed(e["unit_price"],100); discount=fixed(e["discount_pct"],10000)
    if qty<=0 or price<0 or not 0<=discount<=10000: raise ValueError("Invalid sale quantities/prices/discount")
    gross=qty*price
    net=int((Decimal(gross)*(10000-discount)/10000).quantize(Decimal(1),rounding=ROUND_HALF_EVEN))
    conn.execute("""INSERT INTO fact_sales(sale_id,customer_key,product_key,date_key,channel_key,quantity,
        unit_price_cents,discount_bps,gross_cents,net_cents,is_deleted,source_seq)
        VALUES (?,?,?,?,?,?,?,?,?,?,0,?)
        ON CONFLICT(sale_id) DO UPDATE SET customer_key=excluded.customer_key,
        product_key=excluded.product_key,date_key=excluded.date_key,channel_key=excluded.channel_key,
        quantity=excluded.quantity,unit_price_cents=excluded.unit_price_cents,
        discount_bps=excluded.discount_bps,gross_cents=excluded.gross_cents,net_cents=excluded.net_cents,
        is_deleted=0,source_seq=excluded.source_seq""",
        (sale_id,ck,pk[0],dk,ch,qty,price,discount,gross,net,e["seq"]))

def totals(conn):
    return conn.execute("SELECT COUNT(*),COALESCE(SUM(net_cents),0) FROM active_sales").fetchone()

def assert_invariants(conn):
    if conn.execute("PRAGMA foreign_key_check").fetchall():
        raise ValueError("Foreign key violation")
    overlap=conn.execute("""SELECT 1 FROM dim_customer a JOIN dim_customer b
      ON a.customer_id=b.customer_id AND a.effective_from<b.effective_from
      WHERE a.effective_to IS NULL OR a.effective_to>b.effective_from LIMIT 1""").fetchone()
    if overlap: raise ValueError("Overlapping SCD2 versions")
    incorrect=conn.execute("""SELECT 1 FROM fact_sales f JOIN dim_customer c ON c.customer_key=f.customer_key
      JOIN dim_date d ON d.date_key=f.date_key
      WHERE d.full_date<c.effective_from OR (c.effective_to IS NOT NULL AND d.full_date>=c.effective_to)
      LIMIT 1""").fetchone()
    if incorrect: raise ValueError("Incorrect as-of dimension lookup")

def load(db, events):
    # Immutable committed sequence positions must be consecutive and payload-identical on replay.
    init(db)
    with sqlite3.connect(db,timeout=30) as conn:
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("BEGIN IMMEDIATE")
        last=conn.execute("SELECT last_seq FROM etl_checkpoint WHERE stream=?",(STREAM,)).fetchone()[0]
        before=totals(conn)
        first_new=None
        for e in events:
            seq=integer(e["seq"])
            digest=payload_hash(e)
            if seq<=last:
                prior=conn.execute("SELECT payload_hash FROM etl_event WHERE seq=?",(seq,)).fetchone()
                if not prior or prior[0]!=digest:
                    raise ValueError(f"Conflicting replay at sequence {seq}")
                continue
            if seq!=last+1:
                raise ValueError(f"CDC sequence gap: expected {last+1}, received {seq}")
            kind=e["type"]
            if kind=="customer": customer_event(conn,e)
            elif kind=="product": product_event(conn,e)
            elif kind=="sale": sale_event(conn,e)
            else: raise ValueError(f"Unsupported event type: {kind}")
            if first_new is None: first_new=seq
            conn.execute("INSERT INTO etl_event VALUES (?,?)",(seq,digest))
            last=seq
        assert_invariants(conn)
        after=totals(conn)
        if first_new is not None:
            conn.execute("UPDATE etl_checkpoint SET last_seq=? WHERE stream=?",(last,STREAM))
            conn.execute("""INSERT INTO etl_batch(first_seq,last_seq,events_applied,facts_before,facts_after,
                net_cents_before,net_cents_after) VALUES (?,?,?,?,?,?,?)""",
                (first_new,last,last-first_new+1,*[before[0],after[0],before[1],after[1]]))
        return {"applied":0 if first_new is None else last-first_new+1,"checkpoint":last,
                "active_facts":after[0],"net_cents":after[1]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("db",type=Path);p.add_argument("events",type=Path)
    a=p.parse_args()
    events=json.loads(a.events.read_text())
    print(json.dumps(load(a.db,events),indent=2))

if __name__=="__main__":main()
