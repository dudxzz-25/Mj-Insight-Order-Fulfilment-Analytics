"""Create a one-time synthetic initial snapshot event batch from the published demo CSVs."""
import argparse,csv,json
from pathlib import Path
from load_dw import load

def read(path):
    with path.open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))
def snapshot(raw):
    customers=read(raw/"customers.csv")
    products=read(raw/"products.csv")
    sales=read(raw/"sales.csv")
    first=min(s["sale_date"] for s in sales)
    events=[]
    def add(e):events.append(dict(seq=len(events)+1,**e))
    for c in customers:
        add(dict(type="customer",customer_id=c["customer_id"],customer_name=c["customer_name"],
                 state=c["state"],effective_from=first))
    for p in products:
        add(dict(type="product",product_id=p["product_id"],product_name=p["product_name"],category=p["category"]))
    for s in sales:add(dict(type="sale",op="UPSERT",**s))
    return events

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("raw",type=Path);p.add_argument("db",type=Path)
    a=p.parse_args();print(json.dumps(load(a.db,snapshot(a.raw)),indent=2))
