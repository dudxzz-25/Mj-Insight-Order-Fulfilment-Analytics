"""Compare full-precision Oracle CSV, DAX CSV and the independent test fixture."""
import argparse
import csv
from fractions import Fraction
from pathlib import Path

METRICS = "OrderedQuantity CancelledQuantity ShippedQuantity OpenQuantity ReturnedQuantity FillRate EligibleOrders OTIFOrders OTIFRate".split()
TOLERANCE = Fraction(1, 100_000_000)
FIXTURE = Path(__file__).resolve().parent.parent / "01-order-fulfilment/tests/expected_by_order.csv"

def parse(value):
    text = value.strip()
    if text.lower() in {"", "null", "blank", "(blank)"}:
        return None
    return Fraction(text)

def load(path):
    rows = {}
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        for raw in csv.DictReader(f):
            row = {k.strip().split("[")[-1].rstrip("]").casefold(): v for k,v in raw.items()}
            key = row["orderid"].strip()
            if key in rows:
                raise ValueError(f"{path}: duplicate OrderID {key}")
            rows[key] = {m: parse(row[m.casefold()]) for m in METRICS}
    return rows

def compare(a, b, expected_ids, label, writer):
    if set(a) != expected_ids or set(b) != expected_ids:
        raise ValueError(f"{label}: missing or extra OrderIDs")
    failures = 0
    for key in sorted(expected_ids):
        for metric in METRICS:
            x,y = a[key][metric],b[key][metric]
            ok = x == y or (x is not None and y is not None and abs(x-y) <= TOLERANCE)
            failures += not ok
            writer.writerow([label,key,metric,x,y,"PASS" if ok else "FAIL"])
    print(f"{label}: {len(expected_ids)*len(METRICS)} checks; {failures} failures")
    return failures

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("oracle_csv")
    p.add_argument("dax_csv")
    p.add_argument("--out",default="reconciliation.csv")
    args=p.parse_args()
    expected,oracle,dax=map(load,[FIXTURE,args.oracle_csv,args.dax_csv])
    if len(expected)!=200:
        raise ValueError("Expected 200 fixture orders")
    with open(args.out,"w",newline="",encoding="utf-8") as f:
        writer=csv.writer(f)
        writer.writerow(["Comparison","OrderID","Metric","Left","Right","Status"])
        failures=sum(compare(a,b,set(expected),label,writer) for a,b,label in [
            (oracle,expected,"Oracle vs fixture"),(dax,expected,"DAX vs fixture"),
            (oracle,dax,"Oracle vs DAX")])
    return 1 if failures else 0

if __name__ == "__main__":
    raise SystemExit(main())
