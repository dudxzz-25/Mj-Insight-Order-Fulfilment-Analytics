"""Run named parity scenarios against the original SQLite oracle and the native Delta ledger.

In a Databricks notebook import this module and call run(spark, 'catalog.schema', raw_dir).
The namespace must be dedicated to the assessment, and already exist. No cost
or native execution is implied by merely importing this file. Creates fresh
synthetic ledger tables per run, never drops an existing table.
"""
import tempfile, sqlite3,sys,uuid,json
from pathlib import Path
from delta_loader import load,initialize,ident,customer_sql,product_sql,fact_sql
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'04-ecommerce-datawarehouse/production_reference'))
import load_dw
from test_incremental import customer, product, sale
from bootstrap_demo import snapshot
BASE=[customer(),product(),sale()]
def delete(seq=4,id=10):return dict(seq=seq,type='sale',op='DELETE',sale_id=id)
def cases(raw_dir=None):
    # Each element is a batch. Invalid batches are checked against transactional oracle.
    c=[
      ('idempotent_replay',[BASE]),
      ('conflicting_replay_rejected',[[sale(qty=9)]]),
      ('daily_updates_preserve_keys_and_reconcile',[[sale(4,qty=3),sale(5,11,'2025-02-04')]]),
      ('late_sale_uses_event_date_not_capture_date',[[customer(4,'2025-03-01','RJ'),sale(5,11,'2025-02-10'),sale(6,12,'2025-03-10')]]),
      ('late_customer_change_repairs_affected_fact_keys',[[sale(4,11,'2025-04-10'),customer(5,'2025-03-01','RJ'),customer(6,'2025-02-01','MG')]]),
      ('same_boundary_correction_preserves_version_key',[[customer(4,'2025-03-01','RJ'),sale(5,11,'2025-03-10')],[customer(6,'2025-03-01','PR')]]),
      ('delete_excludes_and_reinstatement_reuses_key',[[delete()],[sale(5)]]),
      ('gap_rolls_back_batch',[[sale(4,11),sale(6,12)]]),
      ('missing_dimension_rolls_back_and_holds_checkpoint',[[sale(4,11),sale(5,12,customer_id=99)],[sale(4,11),sale(5,12,customer_id=99)]]),
      ('transient_failure_retries_identical_batch',[[sale(4,11),sale(5,12)]]),
      ('calendar_continuous_across_missing_year',[[sale(4,11,'2027-01-01')]]),
      ('legacy_analytics_view',[]),
      ('invalid_discount_rolls_back',[[sale(4,11,discount='1.1')]]),
      ('missing_customer_history_before_first_version',[[sale(4,11,'2024-12-31')]]),
      ('foreign_keys_and_date_coverage',[]),
      ('months_without_sales_present_in_calendar',[]),
      ('dimension_versions_and_boundary',[[customer(4,'2025-02-03','RJ')]]),
      ('unchanged_assertion_does_not_create_version',[[customer(4,'2025-04-01','SP')]]),
      ('retroactive_event_restores_redundant_boundary',[[customer(4,'2025-04-01','SP'),sale(5,11,'2025-04-10'),customer(6,'2025-03-01','RJ'),sale(7,12,'2025-03-10')]]),
      ('future_move_not_current',[[customer(4,'2099-01-01','RJ')]]),
      ('same_value_correction_merges_and_rekeys',[[customer(4,'2025-03-01','RJ'),sale(5,11,'2025-03-10'),customer(6,'2025-03-01','SP')]]),
      ('source_event_and_batch_audit',[[sale(4,11),sale(5,12)]])]
    if raw_dir:
        original=snapshot(Path(raw_dir));c.append(('full_original_snapshot_and_replay',[original,original]))
    return c

def canonical_local(db):
    with sqlite3.connect(db) as c:
        fact=c.execute("""SELECT f.sale_id,c.customer_id,c.effective_from,p.product_id,d.full_date,ch.channel,f.quantity,
 f.unit_price_cents,f.discount_bps,f.gross_cents,f.net_cents,f.is_deleted,f.source_seq
 FROM fact_sales f JOIN dim_customer c USING(customer_key) JOIN dim_product p USING(product_key)
 JOIN dim_date d USING(date_key) JOIN dim_channel ch USING(channel_key) ORDER BY f.sale_id""").fetchall()
        cust=c.execute('SELECT customer_id,customer_name,state,effective_from,effective_to,source_seq FROM dim_customer ORDER BY customer_id,effective_from').fetchall()
        prod=c.execute('SELECT product_id,product_name,category,source_seq FROM dim_product ORDER BY product_id').fetchall()
        events=c.execute('SELECT seq,payload_hash FROM etl_event ORDER BY seq').fetchall()
        batches=c.execute('SELECT first_seq,last_seq,events_applied FROM etl_batch ORDER BY first_seq').fetchall()
        dates=c.execute('SELECT full_date FROM dim_date ORDER BY full_date').fetchall()
        assertions=c.execute('SELECT customer_id,effective_from,customer_name,state,source_seq FROM customer_assertion ORDER BY customer_id,effective_from').fetchall()
        return dict(fact=fact,customer=cust,product=prod,events=events,batches=batches,dates=dates,assertions=assertions)
def canonical_native(spark,table):
    t=ident(table)
    def rows(q):return [tuple(str(v) if hasattr(v,'isoformat') else int(v) if isinstance(v,bool) else int(v) if type(v).__name__=='Decimal' else v for v in r) for r in spark.sql(q).collect()]
    fact=rows(f"""SELECT sale_id,customer_id,split(customer_key,'[|]')[1],product_id,sale_date,channel,quantity,
 unit_price_cents,discount_bps,gross_cents,net_cents,is_deleted,source_seq FROM ({fact_sql(t)}) ORDER BY sale_id""")
    cust=rows(f'SELECT customer_id,customer_name,state,effective_from,effective_to,source_seq FROM ({customer_sql(t)}) ORDER BY customer_id,effective_from')
    prod=rows(f'SELECT product_id,product_name,category,source_seq FROM ({product_sql(t)}) ORDER BY product_id')
    events=rows(f'SELECT seq,digest FROM {t} ORDER BY seq')
    batches=rows(f'SELECT batch_start_seq,max(seq),count(*) FROM {t} GROUP BY batch_start_seq ORDER BY batch_start_seq')
    dates=rows(f"""SELECT explode(sequence(start_date,end_date,interval 1 day)) AS full_date FROM
 (SELECT trunc(min(sale_date),'YEAR') AS start_date,date_sub(add_months(trunc(max(sale_date),'YEAR'),12),1) AS end_date FROM {t} WHERE kind='sale' AND op='UPSERT') WHERE start_date IS NOT NULL ORDER BY full_date""")
    assertions=rows(f"""SELECT customer_id,effective_from,customer_name,state,seq FROM
 (SELECT *,row_number() over(partition by customer_id,effective_from order by seq desc) rn FROM {t} WHERE kind='customer') WHERE rn=1 ORDER BY customer_id,effective_from""")
    return dict(fact=fact,customer=cust,product=prod,events=events,batches=batches,dates=dates,assertions=assertions)
def run(spark,namespace,raw_dir=None):
    tag=uuid.uuid4().hex[:10];results=[]
    for i,(name,batches) in enumerate(cases(raw_dir),1):
        table=f'{namespace}.mj_p2_{tag}_{i:02}'
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/'reference.db';load_dw.init(db);initialize(spark,table)
            if name!='full_original_snapshot_and_replay':batches=[BASE]+batches
            try:
                for batch in batches:
                    # Inject test failure before durable MERGE; verify old snapshot.
                    if name=='transient_failure_retries_identical_batch' and batch!=BASE:
                        prior=canonical_native(spark,table)
                        def error():raise RuntimeError('simulated failure')
                        try:load(spark,table,batch,before_commit=error)
                        except RuntimeError:pass
                        else:raise AssertionError('Expected injected failure')
                        assert prior==canonical_native(spark,table)
                    local_err=native_err=None
                    try:load_dw.load(db,batch)
                    except ValueError as exc:local_err=str(exc)
                    try:load(spark,table,batch)
                    except ValueError as exc:native_err=str(exc)
                    assert bool(local_err)==bool(native_err),(local_err,native_err)
                    a,b=canonical_local(db),canonical_native(spark,table)
                    for k in a:assert a[k]==b[k],(name,k,len(a[k]),len(b[k]))
                results.append(dict(case=name,status='PASS',table=table))
            except Exception as e:results.append(dict(case=name,status='FAIL',table=table,error=str(e)))
    if not raw_dir:results.append(dict(case='full_original_snapshot_and_replay',status='SKIP',reason='Provide original synthetic raw directory'))
    print(json.dumps(results,indent=2))
    return results
