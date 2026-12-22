"""Independent migration rehearsal using the existing synthetic fixture.
Old contract = flat CSV fields; new contract = simulated ERP tables in SQLite.
No employer data or access to a live production source is required.
"""
import csv, json, sqlite3
from pathlib import Path
from fractions import Fraction
from collections import defaultdict

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / "01-order-fulfilment/data"
REFERENCE = (ROOT / "01-order-fulfilment/tests/reference.sql").read_text()
CUTOFF = "2026-12-20"
SCHEMAS = {
    "Orders": ("OrderID", "Scenario", "OrderDate", "PromisedDate", "CustomerID"),
    "OrderLines": ("LineID", "OrderID", "SKU", "OrderedQty", "CancelledQty", "CancellationDate"),
    "Shipments": ("ShipmentID", "LineID", "DeliveredDate", "Quantity"),
    "Returns": ("ReturnID", "LineID", "ReturnDate", "Quantity"),
}
NUMERIC = {"OrderedQty","CancelledQty","Quantity"}
METRICS = ("OrderedQuantity","CancelledQuantity","ShippedQuantity","OpenQuantity","ReturnedQuantity","FillRate","EligibleOrders","OTIFOrders","OTIFRate")
RATIOS = {"FillRate","OTIFRate"}

def rows(path):
    with path.open(encoding="utf-8-sig",newline="") as f: return list(csv.DictReader(f))
def typed(r,cols):
    return tuple(int(r[c]) if c in NUMERIC else (r[c] or None) for c in cols)
def load_old():
    conn=sqlite3.connect(":memory:")
    for table,cols in SCHEMAS.items():
        conn.execute(f"CREATE TABLE {table} ({','.join(c + (' INTEGER' if c in NUMERIC else ' TEXT') for c in cols)})")
        conn.executemany(f"INSERT INTO {table} VALUES ({','.join('?' for c in cols)})",[typed(r,cols) for r in rows(DATA/(table+".csv"))])
    return conn

def load_new():
    conn=sqlite3.connect(":memory:")
    conn.executescript((HERE/"target_schema.sql").read_text())
    # Simulated target storage: keys have prefixes, dates use YYYYMMDD, cancelled quantity NULL when none.
    def key(x): return "ERP:"+x
    def date(x): return int(x.replace("-","")) if x else None
    for r in rows(DATA/"Orders.csv"):
        conn.execute("INSERT INTO sales_header VALUES(?,?,?,?,?)",(key(r["OrderID"]),r["Scenario"],date(r["OrderDate"]),date(r["PromisedDate"]),key(r["CustomerID"])))
    for r in rows(DATA/"OrderLines.csv"):
        conn.execute("INSERT INTO sales_item VALUES(?,?,?,?,?,?)",(key(r["LineID"]),key(r["OrderID"]),key(r["SKU"]),int(r["OrderedQty"]),int(r["CancelledQty"]) or None,date(r["CancellationDate"])))
    for file,table,idcol,daycol in [("Shipments","delivery","ShipmentID","DeliveredDate"),("Returns","return_event","ReturnID","ReturnDate")]:
        for r in rows(DATA/(file+".csv")):
            conn.execute(f"INSERT INTO {table} VALUES(?,?,?,?)",(key(r[idcol]),key(r["LineID"]),date(r[daycol]),int(r["Quantity"])))
    conn.executescript((HERE/"compatibility_views.sql").read_text())
    return conn

def index(conn,table):
    result={}
    duplicate=[]
    for row in conn.execute("SELECT "+",".join(SCHEMAS[table])+" FROM "+table):
        if row[0] in result: duplicate.append(row[0])
        result[row[0]]=row[1:]
    return result,duplicate

def metric_rows(conn):
    return {r[0]:(r[1],dict(zip(METRICS,r[2:]))) for r in conn.execute(REFERENCE,{"as_of":CUTOFF})}
def norm(value):
    return None if value is None or str(value).strip()=="" else Fraction(str(value))
def equal(a,b,metric):
    a,b=norm(a),norm(b)
    return a==b or (metric in RATIOS and a is not None and b is not None and abs(a-b)<=Fraction(1,100_000_000))
def totals(data):
    additive={m:sum(d[m] for _,d in data.values()) for m in METRICS if m not in RATIOS}
    net=additive["OrderedQuantity"]-additive["CancelledQuantity"]
    eligible=additive["EligibleOrders"]
    return dict(additive,FillRate=Fraction(additive["ShippedQuantity"],net) if net else None,OTIFRate=Fraction(additive["OTIFOrders"],eligible) if eligible else None)
def audit(old,new):
    evidence=[]
    def record(group,key,field,a,b,ok):
        evidence.append((group,key,field,a,b,"PASS" if ok else "FAIL"))
    for table,cols in SCHEMAS.items():
        a,dupa=index(old,table);b,dupb=index(new,table)
        record("key",table,"duplicates",dupa,dupb,not dupa and not dupb)
        record("key",table,"source-only",len(set(a)-set(b)),0,set(a)<=set(b))
        record("key",table,"target-only",0,len(set(b)-set(a)),set(b)<=set(a))
        for key in sorted(set(a)&set(b)):
            for col,x,y in zip(cols[1:],a[key],b[key]):
                record("field",key,col,x,y,x==y)
    a,b=metric_rows(old),metric_rows(new)
    record("metric","all","OrderID domain",len(a),len(b),set(a)==set(b))
    for key in sorted(set(a)&set(b)):
        for m in METRICS:
            x=a[key][1][m];y=b[key][1][m]
            record("metric",key,m,x,y,equal(x,y,m))
    for scenario in ["ALL"]+sorted({s for s,_ in a.values()}|{s for s,_ in b.values()}):
        left=totals({k:v for k,v in a.items() if scenario=="ALL" or v[0]==scenario})
        right=totals({k:v for k,v in b.items() if scenario=="ALL" or v[0]==scenario})
        for m in METRICS: record("aggregate",scenario,m,left[m],right[m],equal(left[m],right[m],m))
    for label,conn in [("legacy",old),("target",new)]:
        for child,parent,field,parentkey in [("OrderLines","Orders","OrderID","OrderID"),("Shipments","OrderLines","LineID","LineID"),("Returns","OrderLines","LineID","LineID")]:
            n=conn.execute(f"SELECT COUNT(*) FROM {child} c LEFT JOIN {parent} p ON c.{field}=p.{parentkey} WHERE p.{parentkey} IS NULL").fetchone()[0]
            record("FK",label,child,0,n,n==0)
    return evidence

def run():
    old,new=load_old(),load_new()
    report=audit(old,new)
    with (HERE/"migration_evidence.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.writer(f);w.writerow(["CheckType","BusinessKey","Field","Before","After","Status"]);w.writerows(report)
    groups=defaultdict(int)
    for row in report: groups[row[0]]+=1
    summary={"snapshot":CUTOFF,"check_counts":dict(groups),"total_checks":len(report),"failures":sum(r[-1]=="FAIL" for r in report),"totals":{k:str(v) for k,v in totals(metric_rows(new)).items()}}
    (HERE/"migration_summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary,indent=2))
    assert summary["failures"]==0
if __name__=="__main__":run()
