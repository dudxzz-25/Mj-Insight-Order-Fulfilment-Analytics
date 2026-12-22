"""Validate a full-precision Retail Desktop store/month export against the CSV reference."""
import argparse,csv
from decimal import Decimal
from pathlib import Path
REFERENCE=Path(__file__).with_name("store_month_reference.csv")
EPS=Decimal("0.0001")
def parse(path,actual=False):
    out={}
    with Path(path).open(encoding="utf-8-sig",newline="") as f:
        for x in csv.DictReader(f):
            r={k.strip().split("[")[-1].rstrip("]").casefold():v for k,v in x.items()}
            key=(int(r.get("storeid", r.get("lojaid"))),r.get("yearmonth", r.get("anomes")).strip())
            if key in out: raise ValueError(f"Duplicate key {key}")
            out[key]=(Decimal(r["revenue"]),Decimal(r["monthly revenue target" if actual else "revenuetarget"]))
            if not all(n.is_finite() for n in out[key]):raise ValueError("Non-finite amount")
    return out
def compare(expected,actual):
    if set(expected)!=set(actual): raise ValueError("Missing or unexpected store/month keys")
    return [(key,field,a,b,abs(a-b)<=EPS) for key in sorted(expected) for field,a,b in zip(("Revenue","RevenueTarget"),expected[key],actual[key])]
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("desktop_export");p.add_argument("--out",default="desktop_store_month_comparison.csv");a=p.parse_args()
    results=compare(parse(REFERENCE),parse(a.desktop_export,True))
    with open(a.out,"w",newline="",encoding="utf-8") as f:
        w=csv.writer(f);w.writerow(["LojaID","AnoMes","Field","Expected","Actual","Status"])
        for k,field,x,y,ok in results:w.writerow([*k,field,x,y,"PASS" if ok else "FAIL"])
    failures=sum(not r[-1] for r in results);print(f"{len(results)} metric comparisons, {failures} failures")
    raise SystemExit(bool(failures))
