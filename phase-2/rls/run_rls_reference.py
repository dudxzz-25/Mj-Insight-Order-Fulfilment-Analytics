"""Independent local SQL access-policy rehearsal, with positive and negative QA cases.
No Power BI engine impersonation; native files are intentionally separate.
"""
import argparse,csv,json,re,sqlite3,sys,tempfile
from decimal import Decimal
from pathlib import Path
from build_rls import ROLES,METRICS
BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[1]
sys.path.insert(0,str(ROOT/'phase-2/qa'))
import qa

def load(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(p,rows,fields):
    with p.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
def db(raw, model):
    # Read the actual model translation, rather than assume raw CSV labels survive Power Query.
    m=(model/'definition/tables/dStores.tmdl').read_text(encoding='utf-8')
    match=re.search(r'Record.FieldOrDefault\(\[(.*?)\], _, _\)',m)
    if not match: raise ValueError('Missing model region translation')
    translation=dict(re.findall(r'\#"([^"]+)" = "([^"]+)"',match[1]))
    if len(translation)!=5: raise ValueError('Incomplete region translation')
    
    c=sqlite3.connect(':memory:')
    c.executescript('CREATE TABLE stores(id INTEGER PRIMARY KEY,region TEXT); CREATE TABLE sales(id INTEGER PRIMARY KEY,store INTEGER,day TEXT,product INTEGER,quantity INTEGER,price REAL,discount REAL); CREATE TABLE targets(store INTEGER,day TEXT,revenue REAL,profit REAL,PRIMARY KEY(store,day));')
    c.executemany('INSERT INTO stores VALUES (?,?)',[(r['LojaID'],translation[r['Regiao']]) for r in load(raw/'dLojas.csv')])
    unique={}
    for r in load(raw/'fVendas.csv'):
        if r['VendaID'] in unique and unique[r['VendaID']]!=r:raise ValueError('Conflicting duplicate')
        unique[r['VendaID']]=r
    c.executemany('INSERT INTO sales VALUES (?,?,?,?,?,?,?)',[(r['VendaID'],r['LojaID'],r['Data'],r['ProdutoID'],r['Quantidade'],r['PrecoUnitario'],r['Desconto'] or '0') for r in unique.values() if int(r['Quantidade'])>0 and Decimal(r['PrecoUnitario'])>=0 and Decimal(r['CustoUnitario'])>=0])
    c.executemany('INSERT INTO targets VALUES (?,?,?,?)',[(r['LojaID'],r['Data'],r['MetaReceita'],r['MetaLucro']) for r in load(raw/'fMetas.csv')])
    assert c.execute('SELECT count(*) FROM sales').fetchone()[0]==15485
    assert c.execute('SELECT count(*) FROM targets').fetchone()[0]==288
    return c

def evaluate(c,role,month):
    # Independently parse the actual delivered role permission, not an expected CSV.
    rule=(BASE/'model_patch/roles'/f'{role}.tmdl').read_text()
    region=re.search(r'tablePermission dStores = dStores\[Region\] = "([^"]+)"',rule)
    if region: allowed=c.execute('SELECT id FROM stores WHERE region=?',(region[1],)).fetchall()
    elif 'tablePermission dStores = FALSE()' in rule:allowed=[]
    else:raise ValueError('Unknown role permission')
    c.execute('DROP VIEW IF EXISTS secured_sales');c.execute('DROP VIEW IF EXISTS secured_targets');c.execute('DROP TABLE IF EXISTS entitlement')
    c.execute('CREATE TEMP TABLE entitlement(id INTEGER PRIMARY KEY)')
    c.executemany('INSERT INTO entitlement VALUES (?)',allowed)
    c.execute('CREATE TEMP VIEW secured_sales AS SELECT s.* FROM sales s JOIN entitlement a ON a.id=s.store')
    c.execute('CREATE TEMP VIEW secured_targets AS SELECT t.* FROM targets t JOIN entitlement a ON a.id=t.store')
    whole=month+'-01'; end=month+'-32' # ISO upper sentinel; no valid calendar date on day 32
    sales='SELECT COUNT(*), SUM(quantity*price*(1-discount)) FROM secured_sales WHERE day>=? AND day<?'
    target='SELECT COUNT(*),SUM(revenue),SUM(profit) FROM secured_targets WHERE day>=? AND day<?'
    allrev=c.execute(sales,(whole,end)).fetchone()[1]; allt=c.execute(target,(whole,end)).fetchone()[1]
    results=[]
    for (s,) in c.execute('SELECT id FROM stores ORDER BY id'):
        allow=c.execute('SELECT count(*) FROM entitlement WHERE id=?',(s,)).fetchone()[0]
        n,rev=c.execute(sales+' AND store=?',(whole,end,s)).fetchone()
        nt,rt,pt=c.execute(target+' AND store=?',(whole,end,s)).fetchone()
        # Target policy: complete calendar month and no unsupported product slice.
        # The raw target may exist at Jan 1, but neither partial-month nor product target is valid.
        def guarded_target(days,full,product_slice):
            return rt if days==full and not product_slice else None
        import calendar
        y,m=map(int,month.split('-')); days=calendar.monthrange(y,m)[1]
        vals=[allow,n,rev,nt,guarded_target(days,days,False),pt,guarded_target(15,days,False),guarded_target(days,days,True),allrev,allt]
        results.append(dict(zip(['ProbeStore',*METRICS],[s,*vals])))
    return results

def main(raw, model):
    c=db(raw, model); stores={int(r['LojaID']):r['Regiao'] for r in load(raw/'dLojas.csv')}
    ref={(int(r['LojaID']),r['AnoMes']):r for r in load(ROOT/'03-retail-sales-analytics/store_month_reference.csv')}
    months=sorted({m for _,m in ref}); native_cases=[]; offline_cases=[]; records=[]; neg=[]
    fields=['ProbeStore',*METRICS]
    for role,region in ROLES.items():
        def expected(m):
            permitted=list({'Manager_Southeast':(1,2,3,4),'Manager_South':(5,6),'Manager_CentralWest':(7,8),'Manager_Northeast':(9,10,11),'Manager_North':(12,),'Deny_All':()}[role])
            allrev=sum((Decimal(ref[s,m]['Revenue']) for s in permitted),Decimal(0)) if permitted else None
            allt=sum((Decimal(ref[s,m]['RevenueTarget']) for s in permitted),Decimal(0)) if permitted else None
            return [dict(zip(fields,[s,int(s in permitted),int(ref[s,m]['SalesRows']) if s in permitted else 0,ref[s,m]['Revenue'] if s in permitted else None,int(s in permitted),ref[s,m]['RevenueTarget'] if s in permitted else None,ref[s,m]['ProfitTarget'] if s in permitted else None,None,None,allrev,allt])) for s in sorted(stores)]
        for m in months:
            es=expected(m); acts=evaluate(c,role,m)
            for er,ar in zip(es,acts):
                for k in METRICS:
                    def val(x):return '' if x is None else str(x)
                    ok,_=qa.compare_value(val(er[k]),val(ar[k]),{'abs_tol':'0' if k in ('AllowedStore','SalesRows','TargetRows') else '0.0001','allow_blank':True})
                    records.append({'role':role,'month':m,'probe':er['ProbeStore'],'metric':k,'status':'PASS' if ok else 'FAIL'})
        ep=BASE/f'{role}_expected.csv';ap=BASE/f'{role}_local_actual.csv'
        write(ep,expected('2025-01'),fields);write(ap,evaluate(c,role,'2025-01'),fields)
        measures=[{'expected':k,'abs_tol':'0' if k in ('AllowedStore','SalesRows','TargetRows') else '0.0001','allow_blank':k not in ('AllowedStore','SalesRows','TargetRows'),'blank_tokens':['','(blank)','null']} for k in METRICS]
        cb={'name':role,'expected':str(ep.relative_to(ROOT)),'actual':str(ap.relative_to(ROOT)),'keys':[{'expected':'ProbeStore'}],'measures':measures,'evidence':'Local SQLite role policy rehearsal; not Power BI role evidence'}
        offline_cases.append(cb)
        native_cases.append({**cb,'actual':f'phase-2/rls/{role}_actual.tsv','actual_csv':{'delimiter':'\t'},'evidence':'Requires native Desktop View As role evidence, role-aware table export'})
        if role=='Manager_Southeast':
            # Prove the QA comparator rejects a leak, missing probe and fabricated zero target.
            original=evaluate(c,role,'2025-01')
            for label,mutate in [('unauthorized revenue',lambda rs:rs[4].update(Revenue=123)),('missing probe',lambda rs:rs.pop()),('partial target zero',lambda rs:rs[0].update(PartialTarget=0))]:
                rs=[dict(row) for row in original];mutate(rs)
                with tempfile.TemporaryDirectory() as d:
                    f=Path(d)/'corrupt.csv';write(f,rs,fields)
                    s,_=qa.run({**cb,'actual':str(f)},ROOT)
                    assert s['failed']>0,label;neg.append({'test':label,'detected_failures':s['failed']})
    for name,cases in [('local_config.json',offline_cases),('native_config.json',native_cases)]:
        (BASE/name).write_text(json.dumps({'cases':cases},indent=2)+'\n')
    failures=[r for r in records if r['status']=='FAIL']
    report={'scope':'Local source SQL entitlement/target reference versus Phase 1 store-month expected reference; not native RLS proof','roles':len(ROLES),'months':len(months),'probes_per_month':12,'metrics_per_probe':len(METRICS),'checks':len(records),'failed':len(failures),'passed':len(records)-len(failures),'negative_controls':neg}
    (BASE/'local_results.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2));assert not failures,failures[:5]
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--model',type=Path,required=True,help='Actual Retail V3 SemanticModel folder');a=p.parse_args();main(a.raw,a.model)
