"""Scan the original PBIP archive, build independent fixture and native DAX export query."""
import csv,json,re,zipfile,sys,hashlib
from pathlib import Path
from collections import defaultdict
from fractions import Fraction
from datetime import date
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SOURCE=ROOT/'01-order-fulfilment'
sys.path.insert(0,str(SOURCE))
from scenario_catalog import SCENARIOS
from validate import load_and_check
from operational_reference import baseline

def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(p,rows):
    with p.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def walk(x):
    if isinstance(x,dict):
        if isinstance(x.get('Measure'),dict):yield x['Measure'].get('Property')
        for v in x.values():yield from walk(v)
    elif isinstance(x,list):
        for v in x:yield from walk(v)
def inventory():
    with zipfile.ZipFile(next((SOURCE/'source').glob('*.zip'))) as z:
        model=json.loads(z.read('MJ_Insight.SemanticModel/model.bim'))
        measures={m['name']:m['expression'] for t in model['model']['tables'] for m in t.get('measures',[])}
        pages=defaultdict(set)
        for p in z.namelist():
            if '/pages/' in p and p.endswith('.json') and not p.endswith('/pages.json'):
                pages[p.split('/pages/')[1].split('/')[0]].update(x for x in walk(json.loads(z.read(p))) if x)
    direct=set.union(*pages.values());assert direct<=set(measures)
    # Unqualified bracket references are measures; qualified table[column] references excluded.
    deps={k:{n for n in re.findall(r"(?<![\w'\]])\[([^\]]+)\]",'\n'.join(v) if isinstance(v,list) else v) if n in measures} for k,v in measures.items()}
    reachable=set(direct)
    while True:
        nxt=reachable|set().union(*(deps[n] for n in reachable))
        if nxt==reachable:break
        reachable=nxt
    native={'OrderedQuantity','CancelledQuantity','ShippedQuantity','OpenQuantity','ReturnedQuantity','FillRate','EligibleOrders','OTIFOrders','OTIFRate'}
    return [dict(measure=m,pages='; '.join(sorted(p for p,v in pages.items() if m in v)),usage='DIRECT' if m in direct else 'INDIRECT' if m in reachable else 'UNREFERENCED_IN_REPORT',dependencies='; '.join(sorted(deps[m])),native_order_export='CAPTURED_PHASE_1' if m in native else 'NOT_IN_PHASE_1_EXPORT',native_phase_2='VERIFIED_NATIVE_2026_12_28' if m in direct and verified_native() else 'NOT_IN_DIRECT_EXPORT') for m in sorted(measures)]

def verified_native():
    try:
        result=json.loads((HERE/'native_evidence/summary.json').read_text())[0]
        return (result['checks']==result['passed']==10143 and result['failed']==0
                and all(hashlib.sha256((HERE/name).read_bytes()).hexdigest()==result[field]
                        for name,field in [('expected.csv','expected_sha256'),('native_actual.csv','actual_sha256')]))
    except (OSError,ValueError,KeyError,IndexError):
        return False

def fixture(extended=False):
    # Independently computed original SQL + hand-labelled fixture used for expected measures.
    order_rows=load_and_check()
    expected={r['OrderID']:r for r in read(SOURCE/'tests/expected_by_order.csv')}
    orders={r['OrderID']:r for r in read(SOURCE/'data/Orders.csv')}
    lines={r['LineID']:r['OrderID'] for r in read(SOURCE/'data/OrderLines.csv')}
    last={}; on_time=defaultdict(int)
    for s in read(SOURCE/'data/Shipments.csv'):
        if s['DeliveredDate']<='2026-12-20':
            oid=lines[s['LineID']];last[oid]=max(last.get(oid,''),s['DeliveredDate'])
            if s['DeliveredDate']<=orders[oid]['PromisedDate']:on_time[oid]+=int(s['Quantity'])
    out=[]
    groups={('TOTAL','ALL'):order_rows}
    for row in order_rows:
        groups[('ORDER',row['OrderID'])]=[row]
        groups.setdefault(('FAMILY',SCENARIOS[row['Scenario']][1]),[]).append(row)
        if extended:
            order=orders[row['OrderID']]
            for group in [('SCENARIO',order['Scenario']),('CUSTOMER',order['CustomerID']),
                          ('SCENARIO_CUSTOMER',order['Scenario']+'|'+order['CustomerID']),
                          ('FAMILY_CUSTOMER',SCENARIOS[row['Scenario']][1]+'|'+order['CustomerID'])]:
                groups.setdefault(group,[]).append(row)
    ints=['OrderedQuantity','CancelledQuantity','ShippedQuantity','OpenQuantity','ReturnedQuantity','EligibleOrders','OTIFOrders']
    ratio=lambda n,d: float(Fraction(n,d)) if d else None
    for (scope,key),rows in groups.items():
        r={k:sum(x[k] for x in rows) for k in ints}; n=len(rows);net=r['OrderedQuantity']-r['CancelledQuantity'];r['Order Count']=n
        active=lambda x:x['OrderedQuantity']>x['CancelledQuantity']
        full=lambda x:active(x) and x['OpenQuantity']==0
        eligible=lambda x:x['EligibleOrders']==1
        r.update({'Net Commitment':net,'NetRetainedQuantity':r['ShippedQuantity']-r['ReturnedQuantity'],
          'FillRate':ratio(r['ShippedQuantity'],net),'OTIFRate':ratio(r['OTIFOrders'],r['EligibleOrders']),
          'Cancellation Rate':ratio(r['CancelledQuantity'],r['OrderedQuantity']),
          'Return Rate':ratio(r['ReturnedQuantity'],r['ShippedQuantity']),'Open Quantity Rate':ratio(r['OpenQuantity'],net),
          'Fully Fulfilled Orders':sum(full(x) for x in rows),'Partially Fulfilled Orders':sum(active(x) and x['ShippedQuantity']>0 and x['OpenQuantity']>0 for x in rows),
          'Unshipped Orders':sum(active(x) and x['ShippedQuantity']==0 for x in rows),'Fully Cancelled Orders':sum(not active(x) for x in rows),
          'Orders With Cancellation':sum(x['CancelledQuantity']>0 for x in rows),'Orders With Return':sum(x['ReturnedQuantity']>0 for x in rows),
          'Overdue Open Orders':sum(eligible(x) and x['OpenQuantity']>0 for x in rows),
          'Overdue Open Quantity':sum(x['OpenQuantity'] for x in rows if eligible(x)),
          'OTIF Missed Orders':r['EligibleOrders']-r['OTIFOrders'],
          'Late Fully Fulfilled Orders':sum(full(x) and eligible(x) and x['OTIFOrders']==0 for x in rows),
          'Active Orders':sum(active(x) for x in rows)})
        r['Not Yet Due Open Quantity']=r['OpenQuantity']-r['Overdue Open Quantity']
        r['Missed Incomplete Orders']=r['OTIF Missed Orders']-r['Late Fully Fulfilled Orders']
        dates=[(date.fromisoformat(last[x['OrderID']])-date.fromisoformat(orders[x['OrderID']]['OrderDate'])).days for x in rows if full(x)]
        r['Average Fulfilment Days']=ratio(sum(dates),len(dates));r['Full Fulfilment Rate']=ratio(r['Fully Fulfilled Orders'],r['Active Orders'])
        e={k:sum(int(expected[x['OrderID']][k]) for x in rows) for k in ints}
        e['FillRate']=ratio(e['ShippedQuantity'],e['OrderedQuantity']-e['CancelledQuantity']);e['OTIFRate']=ratio(e['OTIFOrders'],e['EligibleOrders'])
        r.update({'Expected '+k:v for k,v in e.items()})
        # Independent fixture/SQL comparisons, including blank vs zero, at order grain.
        primary={'OrderedQuantity','ShippedQuantity','OpenQuantity','FillRate','OTIFRate'}
        support=set(ints+['FillRate','OTIFRate'])-primary
        counts={}
        for label,fields in [('Primary ',primary),('Supporting ',support),('',primary|support)]:
            failed=0
            for x in rows:
                f=expected[x['OrderID']]
                for k in fields:
                    a=x[k];b=Fraction(f[k]) if f[k] else None
                    failed+=not ((a is None and b is None) or (a is not None and b is not None and abs(float(a)-float(b))<=1e-8))
            checks=n*len(fields);counts[label+'Checks']=checks;counts[label+'Failed Checks']=failed
            counts[label+'Passed Checks']=checks-failed;counts[label+'Pass Rate']=ratio(checks-failed,checks);counts[label+'Validation Status']='FAIL' if failed else 'PASS'
        r.update(counts);r['OnTimeShippedQuantity']=sum(on_time[x['OrderID']] for x in rows)
        out.append({'Scope':scope,'Key':key,**r})
    return out
def main():
    inv=inventory();write(HERE/'measure_inventory.csv',inv)
    direct=[m['measure'] for m in inv if m['usage']=='DIRECT']
    rows=fixture()
    for r in rows:assert set(direct)<=set(r)
    # Check extended aggregates against the existing independently produced phase-1 operational reference.
    prev={r['Scenario family']:r for r in baseline()}
    checks=0
    for r in rows:
        if r['Scope']=='ORDER':continue
        for k,v in prev[r['Key']].items():
            if k=='Scenario family':continue
            assert (r[k] is None and v is None) or abs(float(r[k])-float(v))<1e-8,(r['Key'],k,r[k],v)
            checks+=1
    cols={m:f'M{i:03}' for i,m in enumerate(direct,1)}
    write(HERE/'expected.csv',[{'Scope':r['Scope'],'Key':r['Key'],**{cols[m]:r[m] for m in direct}} for r in rows])
    args=',\n        '.join(f'"{a}", [{m}]' for m,a in cols.items())
    # Identical key/value schema across TOTAL, FAMILY and ORDER scopes.
    query='EVALUATE\nUNION(\n  ROW("Scope", "TOTAL", "Key", "ALL",\n        '+args+'),\n'
    for i,(scope,column) in enumerate([('FAMILY','Scenario Family'),('ORDER','OrderID')]):
        select=', '.join(f'"{a}", [{a}]' for a in cols.values())
        query+=f'  SELECTCOLUMNS(SUMMARIZECOLUMNS(Orders[{column}],\n        {args}), "Scope", "{scope}", "Key", Orders[{column}], {select})'+(',\n' if i==0 else '\n')
    query+=')\nORDER BY [Scope], [Key]\n'
    (HERE/'all_report_measures.dax').write_text(query)
    cfg={'cases':[{'name':'49 report measures / all scopes','expected':'phase-2/measure-audit/expected.csv','actual':'phase-2/measure-audit/native_actual.csv','evidence':'Native Power BI DAX Query View result supplied by user, 2026-12-28; independent expected fixture' if verified_native() else 'NEW native DAX export required; do not copy expected to actual','keys':[{'expected':'Scope'},{'expected':'Key'}],'measures':[{'name':m,'expected':a,'type':'text' if 'Status' in m else 'number','abs_tol':'0.00000001','allow_blank':True,'blank_tokens':['','(blank)','null']} for m,a in cols.items()]}]}
    (HERE/'native_config.json').write_text(json.dumps(cfg,indent=2)+'\n')
    print(json.dumps({'model_measures':len(inv),'direct':len(direct),'indirect':[m['measure'] for m in inv if m['usage']=='INDIRECT'],'unreferenced':[m['measure'] for m in inv if m['usage']=='UNREFERENCED_IN_REPORT'],'scopes':len(rows),'expected_cells':len(rows)*len(direct),'phase_1_reference_cross_checks':checks,'new_native_cells':10143 if verified_native() else 0},indent=2))
if __name__=='__main__':main()
