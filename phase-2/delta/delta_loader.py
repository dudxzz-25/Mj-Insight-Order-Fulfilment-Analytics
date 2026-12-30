"""Databricks/Fabric Delta event warehouse; run with an authenticated SparkSession.

A single immutable Delta ledger is the atomic committed state. Dimension and fact
views are derived from that ledger, so no partially updated cross-table snapshot
is visible. Run a single writer per ledger; concurrency is deliberately out of scope.
"""
import json,hashlib,re
from decimal import Decimal
from datetime import date
from pathlib import Path

FIELDS="seq BIGINT, kind STRING, digest STRING, customer_id BIGINT, effective_from DATE, customer_name STRING, state STRING, product_id BIGINT, product_name STRING, category STRING, sale_id BIGINT, op STRING, sale_date DATE, channel STRING, quantity BIGINT, unit_price_cents BIGINT, discount_bps BIGINT, batch_start_seq BIGINT"
COLUMNS=[p.split()[0] for p in FIELDS.split(', ')]
def ident(name):
    if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*){0,2}',name):raise ValueError('Invalid identifier')
    return '.'.join('`'+x+'`' for x in name.split('.'))
def integer(value):
    if isinstance(value,bool) or Decimal(str(value))!=int(value):raise ValueError('Invalid integer')
    return int(value)
def required(value):
    if not isinstance(value,str) or not value.strip():raise ValueError('Required text missing')
    return value.strip()
def fixed(value,scale):
    n=Decimal(str(value))*scale
    if not n.is_finite() or n!=n.to_integral_value():raise ValueError('Invalid precision')
    return int(n)
def event_row(e):
    r=dict.fromkeys(COLUMNS); r.update(seq=integer(e['seq']),kind=e['type'],digest=hashlib.sha256(json.dumps(e,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest())
    if r['seq']<1:raise ValueError('Invalid sequence')
    if e['type']=='customer':
        r.update(customer_id=integer(e['customer_id']),effective_from=date.fromisoformat(e['effective_from']),customer_name=required(e['customer_name']),state=required(e['state']))
        if r['effective_from']>=date(9999,12,31):raise ValueError('Unsupported effective boundary')
    elif e['type']=='product':
        r.update(product_id=integer(e['product_id']),product_name=required(e['product_name']),category=required(e['category']))
        # Existing ledgers and Phase 1 fixtures have no product effective date.
        # Preserve their original digest and NULL in the ledger; SQL treats
        # those assertions as the explicitly documented legacy baseline.
        if 'effective_from' in e:
            r['effective_from']=date.fromisoformat(required(e['effective_from']))
            if r['effective_from']>=date(9999,12,31):raise ValueError('Unsupported effective boundary')
    elif e['type']=='sale':
        r.update(sale_id=integer(e['sale_id']),op=e['op'])
        if e['op']=='UPSERT':
            r.update(customer_id=integer(e['customer_id']),product_id=integer(e['product_id']),sale_date=date.fromisoformat(e['sale_date']),channel=required(e['channel']),quantity=integer(e['quantity']),unit_price_cents=fixed(e['unit_price'],100),discount_bps=fixed(e['discount_pct'],10000))
            if r['quantity']<=0 or r['unit_price_cents']<0 or not 0<=r['discount_bps']<=10000:raise ValueError('Invalid sale')
        elif e['op']!='DELETE':raise ValueError('Unsupported sale operation')
    else:raise ValueError('Unsupported event type')
    return tuple(r[c] for c in COLUMNS)

def customer_sql(ledger):
    return f"""WITH ranked AS (
 SELECT *, ROW_NUMBER() OVER(PARTITION BY customer_id,effective_from ORDER BY seq DESC) AS rn
 FROM {ledger} WHERE kind='customer'),
 assertions AS (SELECT * FROM ranked WHERE rn=1),
 compare AS (SELECT *, LAG(state) OVER(PARTITION BY customer_id ORDER BY effective_from) AS prev_state,
 LAG(customer_name) OVER(PARTITION BY customer_id ORDER BY effective_from) AS prev_name FROM assertions),
 changes AS (SELECT * FROM compare WHERE prev_state IS NULL OR state<>prev_state OR customer_name<>prev_name)
 SELECT CONCAT(CAST(customer_id AS STRING),'|',CAST(effective_from AS STRING)) AS customer_key,
 customer_id, customer_name,state,effective_from,
 LEAD(effective_from) OVER(PARTITION BY customer_id ORDER BY effective_from) AS effective_to,seq AS source_seq FROM changes"""
# An undated legacy product assertion describes the baseline, not a change
# inferred from the capture timestamp. Supply real effective dates for changes.
PRODUCT_BASELINE = "CAST('0001-01-01' AS DATE)"

def product_sql(ledger):
    return f"""WITH dated AS (
 SELECT product_id,product_name,category,seq,COALESCE(effective_from,{PRODUCT_BASELINE}) AS effective_from
 FROM {ledger} WHERE kind='product'),
 ranked AS (SELECT *,ROW_NUMBER() OVER(PARTITION BY product_id,effective_from ORDER BY seq DESC) AS rn FROM dated),
 assertions AS (SELECT * FROM ranked WHERE rn=1),
 compare AS (SELECT *,LAG(category) OVER(PARTITION BY product_id ORDER BY effective_from) AS prev_category,
 LAG(product_name) OVER(PARTITION BY product_id ORDER BY effective_from) AS prev_name FROM assertions),
 changes AS (SELECT * FROM compare WHERE prev_category IS NULL OR category<>prev_category OR product_name<>prev_name)
 SELECT CONCAT(CAST(product_id AS STRING),'|',CAST(effective_from AS STRING)) AS product_key,
 product_id,product_name,category,effective_from,
 LEAD(effective_from) OVER(PARTITION BY product_id ORDER BY effective_from) AS effective_to,seq AS source_seq
 FROM changes"""
def fact_sql(ledger):
    return f"""WITH sales AS (SELECT *,ROW_NUMBER() OVER(PARTITION BY sale_id ORDER BY seq DESC) AS rn FROM {ledger} WHERE kind='sale'),
 upserts AS (SELECT *,ROW_NUMBER() OVER(PARTITION BY sale_id ORDER BY seq DESC) AS rn FROM {ledger} WHERE kind='sale' AND op='UPSERT'),
 customers AS ({customer_sql(ledger)}), products AS ({product_sql(ledger)})
 SELECT s.sale_id, c.customer_key, u.customer_id,u.product_id,p.product_key,p.category AS product_category,u.sale_date,u.channel,u.quantity,u.unit_price_cents,u.discount_bps,
 CAST(u.quantity AS DECIMAL(38,0))*u.unit_price_cents AS gross_cents,
 CAST(BROUND(CAST(u.quantity AS DECIMAL(28,0))*u.unit_price_cents*(10000-u.discount_bps)/10000,0) AS BIGINT) AS net_cents,
 s.op='DELETE' AS is_deleted,s.seq AS source_seq
 FROM sales s LEFT JOIN upserts u ON s.sale_id=u.sale_id AND u.rn=1
 LEFT JOIN customers c ON u.customer_id=c.customer_id AND u.sale_date>=c.effective_from AND (c.effective_to IS NULL OR u.sale_date<c.effective_to)
 LEFT JOIN products p ON u.product_id=p.product_id AND u.sale_date>=p.effective_from AND (p.effective_to IS NULL OR u.sale_date<p.effective_to)
 WHERE s.rn=1"""
def checks_sql(ledger):
    # A sale must have previously asserted customer and product versions
    # covering its sale date at its event sequence; final views catch gaps. A deleted
    # sale requires a preceding full image.
    return f"""SELECT e.seq FROM {ledger} e WHERE e.kind='sale' AND (
 (e.op='DELETE' AND NOT EXISTS (SELECT 1 FROM {ledger} u WHERE u.kind='sale' AND u.op='UPSERT' AND u.sale_id=e.sale_id AND u.seq<e.seq))
 OR (e.op='UPSERT' AND (
 NOT EXISTS (SELECT 1 FROM {ledger} c WHERE c.kind='customer' AND c.customer_id=e.customer_id AND c.effective_from<=e.sale_date AND c.seq<e.seq)
 OR NOT EXISTS (SELECT 1 FROM {ledger} p WHERE p.kind='product' AND p.product_id=e.product_id AND COALESCE(p.effective_from,{PRODUCT_BASELINE})<=e.sale_date AND p.seq<e.seq))))"""
def undated_product_changes_sql(ledger,checkpoint):
    # Do not silently turn an undated update into a rewrite of past sales.
    # Existing undated history stays readable; replays do not count as changes.
    return f"""SELECT e.seq FROM {ledger} e
 WHERE e.kind='product' AND e.seq>{checkpoint} AND e.effective_from IS NULL
 AND EXISTS (SELECT 1 FROM {ledger} p WHERE p.kind='product' AND p.product_id=e.product_id AND p.seq<e.seq)"""
def initialize(spark,table):
    t=ident(table)
    spark.sql(f'CREATE TABLE IF NOT EXISTS {t} ({FIELDS}) USING DELTA')
def load(spark,table,events,before_commit=None):
    t=ident(table); initialize(spark,table)
    # Batch source payload validation is before the atomic MERGE.
    rows=[event_row(e) for e in events]
    by_seq={}
    for r in rows:
        if r[0] in by_seq and r!=by_seq[r[0]]:raise ValueError('Conflicting replay inside batch')
        by_seq[r[0]]=r
    if not rows:return {'applied':0}
    incoming=spark.createDataFrame(list(by_seq.values()),FIELDS)
    incoming.createOrReplaceTempView('_mj_incoming')
    if spark.sql(f'SELECT 1 FROM _mj_incoming i JOIN {t} t ON i.seq=t.seq WHERE i.digest<>t.digest LIMIT 1').take(1):raise ValueError('Conflicting replay')
    last=spark.sql(f'SELECT COALESCE(MAX(seq),0) AS checkpoint FROM {t}').first()['checkpoint']
    new=sorted(k for k in by_seq if k>last)
    if new and new!=list(range(last+1,last+1+len(new))):raise ValueError('CDC sequence gap')
    spark.sql(f'CREATE OR REPLACE TEMP VIEW _mj_candidate AS SELECT * FROM {t} UNION ALL SELECT * FROM _mj_incoming WHERE seq>{last}')
    if spark.sql(undated_product_changes_sql('_mj_candidate',last)+' LIMIT 1').take(1):raise ValueError('Product update requires effective_from')
    if spark.sql(checks_sql('_mj_candidate')+' LIMIT 1').take(1):raise ValueError('Missing dimension or delete before known full image')
    if spark.sql(f'SELECT 1 FROM ({fact_sql("_mj_candidate")}) WHERE customer_key IS NULL OR product_key IS NULL LIMIT 1').take(1):raise ValueError('Missing customer or product history')
    if new:
        select=', '.join(str(new[0])+' AS batch_start_seq' if c=='batch_start_seq' else c for c in COLUMNS)
        if before_commit: before_commit()  # test injection before any durable change
        spark.sql(f'MERGE INTO {t} AS t USING (SELECT {select} FROM _mj_incoming WHERE seq>{last}) AS s ON t.seq=s.seq WHEN NOT MATCHED THEN INSERT *')
    return {'applied':len(new),'checkpoint':new[-1] if new else last}
def publish_views(spark,table,prefix):
    t=ident(table)
    for name,sql in [('dim_customer',customer_sql(t)),('dim_product',product_sql(t)),('fact_sales',fact_sql(t))]:
        spark.sql(f'CREATE OR REPLACE VIEW {ident(prefix+"_"+name)} AS {sql}')
    spark.sql(f'CREATE OR REPLACE VIEW {ident(prefix+"_active_sales")} AS SELECT * FROM {ident(prefix+"_fact_sales")} WHERE NOT is_deleted')

    spark.sql(f"CREATE OR REPLACE VIEW {ident(prefix+'_product_current')} AS SELECT * FROM {ident(prefix+'_dim_product')} WHERE effective_from<=current_date() AND (effective_to IS NULL OR effective_to>current_date())")
    spark.sql(f"CREATE OR REPLACE VIEW {ident(prefix+'_customer_current')} AS SELECT * FROM {ident(prefix+'_dim_customer')} WHERE effective_from<=current_date() AND (effective_to IS NULL OR effective_to>current_date())")
    spark.sql(f"CREATE OR REPLACE VIEW {ident(prefix+'_customer_assertion')} AS SELECT customer_id,effective_from,customer_name,state,seq AS source_seq FROM (SELECT *,ROW_NUMBER() OVER(PARTITION BY customer_id,effective_from ORDER BY seq DESC) AS rn FROM {t} WHERE kind='customer') WHERE rn=1")
    spark.sql(f"CREATE OR REPLACE VIEW {ident(prefix+'_dim_date')} AS SELECT explode(sequence(start_date,end_date,interval 1 day)) AS full_date FROM (SELECT trunc(min(sale_date),'YEAR') AS start_date, date_sub(add_months(trunc(max(sale_date),'YEAR'),12),1) AS end_date FROM {t} WHERE kind='sale' AND op='UPSERT') WHERE start_date IS NOT NULL")
    spark.sql(f"CREATE OR REPLACE VIEW {ident(prefix+'_etl_batch')} AS SELECT batch_start_seq AS first_seq,max(seq) AS last_seq,count(*) AS events_applied FROM {t} GROUP BY batch_start_seq")
    spark.sql(f"CREATE OR REPLACE VIEW {ident(prefix+'_dim_channel')} AS SELECT DISTINCT channel FROM {t} WHERE kind='sale' AND op='UPSERT'")
    spark.sql(f"CREATE OR REPLACE VIEW {ident(prefix+'_fact_sales_analytics')} AS SELECT *, unit_price_cents/100.0 AS unit_price,discount_bps/10000.0 AS discount_pct,gross_cents/100.0 AS gross_amount,net_cents/100.0 AS net_amount FROM {ident(prefix+'_fact_sales')}")
