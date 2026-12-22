"""Run the SQL reference, compare to hand-labelled expectations, and export audit evidence.
Optional --dax-export PATH compares actual results exported from Power BI (not simulated).
"""
from pathlib import Path
import csv
import sqlite3
import math
import argparse
from fractions import Fraction
from datetime import date
from collections import Counter

ROOT=Path(__file__).resolve().parent
AS_OF="2026-12-20"
METRICS=["OrderedQuantity","CancelledQuantity","ShippedQuantity","OpenQuantity","ReturnedQuantity","FillRate","EligibleOrders","OTIFOrders","OTIFRate"]
RATES={"FillRate","OTIFRate"}

def read(path):
    with path.open(newline="",encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))
def write(path, rows):
    with path.open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
def req(condition, message):
    if not condition:
        raise AssertionError(message)
def load_and_check():
    tables={name:read(ROOT/"data"/f"{name}.csv") for name in ("Orders","OrderLines","Shipments","Returns")}
    keys={"Orders":"OrderID","OrderLines":"LineID","Shipments":"ShipmentID","Returns":"ReturnID"}
    for name,rows in tables.items():
        req(len(rows)==len({r[keys[name]] for r in rows}),f"Duplicate key in {name}")
    orders={r["OrderID"]:r for r in tables["Orders"]}
    req(len(orders)==200,"Expected 200 distinct orders")
    req(len(Counter(r["Scenario"] for r in orders.values()))==20 and
        set(Counter(r["Scenario"] for r in orders.values()).values())=={10},"Expected 20 scenarios, 10 orders each")
    lines={r["LineID"]:r for r in tables["OrderLines"]}
    req({r["OrderID"] for r in lines.values()}==set(orders),"Order/line coverage mismatch")
    ship_by_line={k:[] for k in lines}
    ret_by_line={k:[] for k in lines}
    for l in lines.values():
        o=orders[l["OrderID"]]
        req(o["OrderDate"]<=AS_OF and o["OrderDate"]<=o["PromisedDate"],"Invalid order dates")
        q,c=int(l["OrderedQty"]),int(l["CancelledQty"])
        req(q>0 and 0<=c<=q,"Invalid quantities")
        req((not c and not l["CancellationDate"]) or
            (c>0 and o["OrderDate"]<=l["CancellationDate"]<=min(AS_OF,o["PromisedDate"])),"Invalid cancellation")
    for name, bucket, datecol in [("Shipments",ship_by_line,"DeliveredDate"),("Returns",ret_by_line,"ReturnDate")]:
        for r in tables[name]:
            l=lines[r["LineID"]]
            req(int(r["Quantity"])>0 and r[datecol]>=orders[l["OrderID"]]["OrderDate"],f"Invalid event in {name}")
            bucket[r["LineID"]].append(r)
    for k,l in lines.items():
        shipments,returns=ship_by_line[k],ret_by_line[k]
        req(sum(int(r["Quantity"]) for r in shipments)<=int(l["OrderedQty"])-int(l["CancelledQty"]),"Over-delivery outside scope")
        for event_date in {r["ReturnDate"] for r in returns}:
            req(sum(int(r["Quantity"]) for r in returns if r["ReturnDate"]<=event_date)<=
                sum(int(s["Quantity"]) for s in shipments if s["DeliveredDate"]<=event_date),"Return exceeds delivered quantity")
    conn=sqlite3.connect(":memory:")
    conn.row_factory=sqlite3.Row
    for table,rows in tables.items():
        fields=list(rows[0])
        types=["INTEGER" if k in {"Quantity","OrderedQty","CancelledQty"} else "TEXT" for k in fields]
        conn.execute(f"CREATE TABLE {table} ({','.join(k+' '+t for k,t in zip(fields,types))})")
        conn.executemany(f"INSERT INTO {table} VALUES ({','.join('?' for _ in fields)})",
                         [[int(r[k]) if t=="INTEGER" else r[k] or None for k,t in zip(fields,types)] for r in rows])
    actual=[dict(r) for r in conn.execute((ROOT/"tests"/"reference.sql").read_text(),{"as_of":AS_OF})]
    conn.close()
    return actual

def parse(v):
    if v is None or str(v).strip().lower() in {"","(blank)","blank","null"}: return None
    return float(Fraction(str(v).strip()))
def normalized(row):
    result={}
    for key,value in row.items():
        key=key.strip()
        if "[" in key and key.endswith("]"): key=key.split("[")[-1][:-1]
        result[key]=value
    return result
def compare(expected,actual,source):
    actual={r["OrderID"]:r for r in actual}
    req(set(actual)=={r["OrderID"] for r in expected},f"{source}: different order sets")
    audit=[]
    for e in expected:
        a=actual[e["OrderID"]]
        for metric in METRICS:
            x,y=parse(e[metric]),parse(a[metric])
            ok=(x is None and y is None) or (x is not None and y is not None and math.isclose(x,y,rel_tol=1e-9,abs_tol=1e-9))
            audit.append(dict(OrderID=e["OrderID"],Scenario=e["Scenario"],Metric=metric,Expected=e[metric],
                              Actual=a[metric],Engine=source,Status="PASS" if ok else "FAIL"))
    return audit
def main():
    args=argparse.ArgumentParser()
    args.add_argument("--dax-export",type=Path)
    args=args.parse_args()
    expected=read(ROOT/"tests"/"expected_by_order.csv")
    actual=load_and_check()
    write(ROOT/"results"/"sql_actual_by_order.csv",actual)
    audit=compare(expected,actual,"SQLite reference")
    write(ROOT/"results"/"expected_vs_sql.csv",audit)
    failures=sum(a["Status"]=="FAIL" for a in audit)
    totals={k:sum(r[k] for r in actual) for k in METRICS if k not in RATES}
    totals["FillRate"]=totals["ShippedQuantity"]/(totals["OrderedQuantity"]-totals["CancelledQuantity"])
    totals["OTIFRate"]=totals["OTIFOrders"]/totals["EligibleOrders"]
    summary=[f"Snapshot: {AS_OF}",f"Orders: {len(actual)}",f"Scenarios: 20",
             f"Reference engine: SQLite",f"Metric comparisons: {len(audit)}",f"Failures: {failures}",
             "DAX execution: NOT RUN (Power BI Desktop validation required).","", "Portfolio totals:"]
    summary.extend(f"{k}: {v:.8f}" if k in RATES else f"{k}: {v}" for k,v in totals.items())
    if args.dax_export:
        dax=[normalized(r) for r in read(args.dax_export)]
        req(len(dax)==len(expected) and len({r["OrderID"] for r in dax})==len(expected),"Invalid DAX export order count")
        d_audit=compare(expected,dax,"Power BI exported DAX")
        write(ROOT/"results"/"expected_vs_dax.csv",d_audit)
        d_fail=sum(r["Status"]=="FAIL" for r in d_audit)
        summary[6]=f"DAX export comparisons: {len(d_audit)}; failures: {d_fail}"
        failures+=d_fail
    result="\n".join(summary)+"\n"
    (ROOT/"results"/"validation_summary.txt").write_text(result,encoding="utf-8")
    print(result)
    req(failures==0,f"{failures} metric mismatches")
if __name__=="__main__":
    main()
