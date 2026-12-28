"""Local security rehearsal: all 63 nonempty combinations of the six delivered roles.
Not native Power BI impersonation; verify actual identity assignments separately.
"""
import argparse,itertools,json,re,zipfile
from pathlib import Path
from decimal import Decimal
from run_rls_reference import db,BASE,ROOT,load
from build_rls import ROLES

EXPECTED={'Manager_Southeast':{1,2,3,4},'Manager_South':{5,6},'Manager_CentralWest':{7,8},
          'Manager_Northeast':{9,10,11},'Manager_North':{12},'Deny_All':set()}

def run(raw,model):
    c=db(raw,model)
    rules={}
    with zipfile.ZipFile(ROOT/'phase-2/models/06_RLS_PBIP.zip') as z:
        for role in ROLES:
            matches=[n for n in z.namelist() if n.endswith('/roles/'+role+'.tmdl')]
            assert len(matches)==1,(role,matches)
            rule=z.read(matches[0]).decode('utf-8-sig')
            assert rule.strip()==(BASE/'model_patch/roles'/f'{role}.tmdl').read_text().strip()
            m=re.search(r'tablePermission dStores = dStores\[Region\] = "([^"]+)"',rule)
            if m: rules[role]={i for (i,) in c.execute('SELECT id FROM stores WHERE region=?',(m[1],))}
            else:
                assert 'tablePermission dStores = FALSE()' in rule
                rules[role]=set()
    ref={(int(r['LojaID']),r['AnoMes']):r for r in load(ROOT/'03-retail-sales-analytics/store_month_reference.csv')}
    months=sorted({m for _,m in ref})
    checks=0; cases=0
    for n in range(1,len(rules)+1):
        for selected in itertools.combinations(rules,n):
            permitted=set.union(*(rules[r] for r in selected))
            expected=set.union(*(EXPECTED[r] for r in selected))
            assert permitted==expected,(selected,permitted,expected)
            checks+=1;cases+=1
            c.execute('DROP TABLE IF EXISTS entitlement')
            c.execute('CREATE TEMP TABLE entitlement(id INTEGER PRIMARY KEY)')
            c.executemany('INSERT INTO entitlement VALUES (?)',[(i,) for i in permitted])
            for month in months:
                low,high=month+'-01',month+'-32'
                sales=dict((s,(n,revenue)) for s,n,revenue in c.execute('SELECT store,COUNT(*),SUM(quantity*price*(1-discount)) FROM sales JOIN entitlement ON store=entitlement.id WHERE day>=? AND day<? GROUP BY store',(low,high)))
                targets=dict((s,(n,revenue,profit)) for s,n,revenue,profit in c.execute('SELECT store,COUNT(*),SUM(revenue),SUM(profit) FROM targets JOIN entitlement ON store=entitlement.id WHERE day>=? AND day<? GROUP BY store',(low,high)))
                assert set(sales)<=expected and set(targets)==expected;checks+=2
                for store in range(1,13):
                    row=ref[store,month]
                    actual=sales.get(store,(0,None));target=targets.get(store,(0,None,None))
                    wanted=(int(row['SalesRows']),Decimal(row['Revenue'])) if store in expected else (0,None)
                    wanted_target=(1,Decimal(row['RevenueTarget']),Decimal(row['ProfitTarget'])) if store in expected else (0,None,None)
                    for a,b in zip((*actual,*target),(*wanted,*wanted_target)):
                        assert (a is None and b is None) or (a is not None and b is not None and abs(Decimal(str(a))-Decimal(b))<=Decimal('0.0001')),(selected,month,store,a,b)
                        checks+=1
    c.close()
    return {'scope':'Local SQLite union of all actual delivered TMDL role predicates; independent store-month reference; NOT native Power BI role impersonation','role_combinations':cases,'months':len(months),'passed':checks,'failed':0,'deny_all_note':'Power BI grants union of selected roles; Deny_All is not an overriding deny.'}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('model',type=Path)
    a=p.parse_args();print(json.dumps(run(a.raw,a.model),indent=2))
