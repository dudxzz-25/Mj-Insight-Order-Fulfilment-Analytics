"""Independent CSV audit; does not execute Power BI/DAX. Python standard library."""
import argparse, csv, json
from pathlib import Path
from collections import defaultdict, Counter
from decimal import Decimal as D
from datetime import date, timedelta

def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))
def revenue(r):
    return D(r['Quantidade'])*D(r['PrecoUnitario'])*(1-D(r['Desconto'] or '0'))
def total(rows):
    return sum(map(revenue, rows), D(0))
def yoy(curr, prev):
    return (curr/prev-1)*100
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('raw_dir',type=Path)
    p.add_argument('--out',type=Path,default=Path('.'))
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    raw=read(a.raw_dir/'fVendas.csv')
    groups=defaultdict(list)
    for line,r in enumerate(raw,2):
        groups[r['VendaID']].append((line,r))
    duplicate={k:v for k,v in groups.items() if len(v)>1}
    conflicts=[k for k,v in duplicate.items() if len({tuple(r.items()) for _,r in v})>1]
    if conflicts: raise ValueError(f'Conflicting duplicate keys: {conflicts}')
    unique=[v[0][1] for v in groups.values()]
    valid=[r for r in unique if int(r['Quantidade'])>0 and D(r['PrecoUnitario'])>=0 and D(r['CustoUnitario'])>=0]
    with (a.out/'duplicate_rows.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f)
        w.writerow(['VendaID','RawCsvLine','GroupCount','IdenticalPayload','ReferenceRepresentative','ReferenceExcludedCopy'])
        for id,group in sorted(duplicate.items(),key=lambda x:int(x[0])):
            for line,r in group:
                w.writerow([id,line,len(group),True,line==group[0][0],line!=group[0][0]])
    annual={y:total([r for r in valid if r['Data'][:4]==y]) for y in ('2024','2025')}
    h1={y:total([r for r in valid if r['Data'][:4]==y and r['Data'][5:]<='06-30']) for y in annual}
    cost=sum(D(r['Quantidade'])*D(r['CustoUnitario']) for r in valid)
    meta=read(a.raw_dir/'fMetas.csv')
    targets=Counter((m['LojaID'],m['Data'][:7]) for m in meta)
    stores=set(m['LojaID'] for m in meta)
    sales_groups=defaultdict(list)
    for r in valid:
        sales_groups[(r['LojaID'],r['Data'][:7])].append(r)
    meta_by_key={(r['LojaID'],r['Data'][:7]):r for r in meta}
    months={f"{y}-{m:02}" for y in (2024,2025) for m in range(1,13)}
    assert set(targets)=={(store,month) for store in stores for month in months}
    assert not (set(sales_groups)-set(targets))
    with (a.out/'store_month_reference.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f)
        w.writerow(['LojaID','AnoMes','SalesRows','Revenue','RevenueTarget','RevenueAttainment','Profit','ProfitTarget'])
        for key in sorted(targets,key=lambda k:(k[1],int(k[0]))):
            rows=sales_groups[key]; m=meta_by_key[key]; rev=total(rows)
            cost_here=sum((D(r['Quantidade'])*D(r['CustoUnitario']) for r in rows),D(0))
            target=D(m['MetaReceita'])
            w.writerow([*key,len(rows),rev,target,rev/target if target else '',rev-cost_here,m['MetaLucro']])
    assert sum(total(rows) for rows in sales_groups.values())==total(valid)
    assert sum(len(rows) for rows in sales_groups.values())==len(valid)
    assert all(date(2024,1,1)<=date.fromisoformat(r['Data'])<=date(2025,12,31) for r in valid)
    summary=dict(raw_rows=len(raw),valid_rows=len(valid),duplicate_ids=len(duplicate),duplicate_copies_removed=len(raw)-len(unique),conflicting_duplicate_ids=len(conflicts),quality_filter_removed=len(unique)-len(valid),null_discounts_after_dedup=sum(not r['Desconto'] for r in valid),unique_orders=len(set(r['PedidoID'] for r in valid)),revenue_total=str(total(valid)),cost_total=str(cost),profit_total=str(total(valid)-cost),annual_revenue={k:str(v) for k,v in annual.items()},annual_growth_pct=str(yoy(annual['2025'],annual['2024'])),jan_jun_revenue={k:str(v) for k,v in h1.items()},jan_jun_growth_pct=str(yoy(h1['2025'],h1['2024'])),target_rows=len(meta),unique_store_month_keys=len(targets),target_duplicate_keys=sum(n!=1 for n in targets.values()),target_dates_first_of_month=all(m['Data'].endswith('-01') for m in meta),target_stores=len(stores),sales_store_month_groups=sum(bool(v) for v in sales_groups.values()),unmatched_sales_store_month_keys=0,target_revenue_total=str(sum(D(r['MetaReceita']) for r in meta)))
    assert (len(raw),len(valid),len(duplicate),len(conflicts))==(15513,15485,28,0)
    assert len(meta)==len(targets)==288 and len(stores)==12
    assert summary['target_dates_first_of_month']
    assert yoy(annual['2025'],annual['2024']).quantize(D('.01'))==D('20.32')
    (a.out/'audit_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))

if __name__=='__main__':main()
