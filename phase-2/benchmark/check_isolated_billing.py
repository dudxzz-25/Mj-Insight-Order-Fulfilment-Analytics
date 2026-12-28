"""Fail closed on shared, incomplete, overlapping or cache-hit cost records.
Returns estimated list price of isolated workload interval, NOT exact query cost.
"""
import argparse,csv,json
from pathlib import Path
from datetime import datetime,timedelta,timezone
from decimal import Decimal

def ts(s):
    d=datetime.fromisoformat(s.replace('Z','+00:00'))
    if d.tzinfo is None:raise ValueError('Explicit UTC offset required')
    return d.astimezone(timezone.utc)
def verify(variant,start,end,activity,billing):
    a,b=ts(start),ts(end)
    if variant not in ('raw','agg') or a.minute or a.second or a.microsecond or b-a!=timedelta(hours=1):raise ValueError('Require one complete UTC hour')
    if len(activity)!=18 or len({r['statement_id'] for r in activity})!=18:raise ValueError('Require exactly 18 distinct successful tagged statements and no other activity')
    required={f'mj_iso_{variant}_{w}_{r}' for w in ('14d','90d','365d') for r in ('warmup','r1','r2','r3','r4','r5')}
    if {r['tag'] for r in activity}!=required:raise ValueError('Missing, mixed or unrelated work')
    for r in activity:
        if r['execution_status']!='FINISHED' or r['from_result_cache'].lower()!='false' or not a<=ts(r['start_time'])<=ts(r['end_time'])<=b:raise ValueError('Incomplete or cached execution; boundary overlap')
    if not billing or len({r['record_id'] for r in billing})!=len(billing):raise ValueError('Usage missing or duplicated; wait for telemetry')
    units=Decimal(0);cost=Decimal(0)
    for r in billing:
        if not a<=ts(r['usage_start_time'])<ts(r['usage_end_time'])<=b or r['matching_prices']!='1' or r['currency_code']!='USD' or r['usage_unit']!='DBU':raise ValueError('Unattributable billing row')
        u,p=Decimal(r['usage_quantity']),Decimal(r['list_price'])
        if not u.is_finite() or not p.is_finite() or p<0:raise ValueError('Invalid billing amount')
        units+=u;cost+=u*p
    if units<=0 or cost<0:raise ValueError('No positive net usage evidence')
    return {'variant':variant,'start':a.isoformat(),'end':b.isoformat(),'executions':18,'dbu':str(units),'estimated_interval_list_price_usd':str(cost),'qualification':'Includes warmup, compute startup/idle overhead and measured runs. Not an invoice or exact per-query cost.'}
def read(path):
    with Path(path).open(newline='',encoding='utf-8-sig') as f:return list(csv.DictReader(f))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('variant');p.add_argument('start');p.add_argument('end');p.add_argument('activity');p.add_argument('billing');a=p.parse_args()
    print(json.dumps(verify(a.variant,a.start,a.end,read(a.activity),read(a.billing)),indent=2))
