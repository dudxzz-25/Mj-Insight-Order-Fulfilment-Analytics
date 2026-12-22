"""Compare full-precision Oracle CSV, DAX CSV and the independent test fixture."""
import argparse
import csv
from fractions import Fraction
from pathlib import Path

METRICS = "OrderedQuantity CancelledQuantity ShippedQuantity OpenQuantity ReturnedQuantity FillRate EligibleOrders OTIFOrders OTIFRate".split()
RATIOS = {"FillRate", "OTIFRate"}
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
            if not key or not row["scenario"].strip():
                raise ValueError(f"{path}: empty order key or scenario")
            metrics = {m: parse(row[m.casefold()]) for m in METRICS}
            for m, value in metrics.items():
                if m not in RATIOS and (value is None or value.denominator != 1 or value < 0):
                    raise ValueError(f"{path}: invalid integer metric {m} for {key}")
                if m in RATIOS and value is not None and not 0 <= value <= 1:
                    raise ValueError(f"{path}: invalid ratio {m} for {key}")
            rows[key] = dict(metrics, Scenario=row["scenario"].strip())
    return rows

def compare(a, b, expected_ids, label, writer, scenario_writer=None):
    if set(a) != expected_ids or set(b) != expected_ids:
        raise ValueError(f"{label}: missing or extra OrderIDs")
    failures = scenario_failures = 0
    for key in sorted(expected_ids):
        same_scenario = a[key]["Scenario"] == b[key]["Scenario"]
        scenario_failures += not same_scenario
        if scenario_writer:
            scenario_writer.writerow([label,key,a[key]["Scenario"],b[key]["Scenario"],"PASS" if same_scenario else "FAIL"])
        for metric in METRICS:
            x,y = a[key][metric],b[key][metric]
            ok = x == y or (metric in RATIOS and x is not None and y is not None and abs(x-y) <= TOLERANCE)
            failures += not ok
            writer.writerow([label,key,metric,x,y,"PASS" if ok else "FAIL"])
    print(f"{label}: {len(expected_ids)*len(METRICS)} checks; {failures} failures")
    print(f"{label}: {len(expected_ids)} scenario identity checks; {scenario_failures} failures")
    return failures + scenario_failures

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("oracle_csv")
    p.add_argument("dax_csv")
    p.add_argument("--out",default="reconciliation.csv")
    p.add_argument("--scenario-out",default=None)
    args=p.parse_args()
    expected,oracle,dax=map(load,[FIXTURE,args.oracle_csv,args.dax_csv])
    if len(expected)!=200:
        raise ValueError("Expected 200 fixture orders")
    scenario_path = args.scenario_out or str(Path(args.out).with_name("scenario_identity.csv"))
    if Path(args.out).resolve() == Path(scenario_path).resolve():
        raise ValueError("Metric and scenario outputs must be different")
    with open(args.out,"w",newline="",encoding="utf-8") as f, open(scenario_path,"w",newline="",encoding="utf-8") as sf:
        writer=csv.writer(f)
        writer.writerow(["Comparison","OrderID","Metric","Left","Right","Status"])
        sw=csv.writer(sf)
        sw.writerow(["Comparison","OrderID","LeftScenario","RightScenario","Status"])
        failures=sum(compare(a,b,set(expected),label,writer,sw) for a,b,label in [
            (oracle,expected,"Oracle vs fixture"),(dax,expected,"DAX vs fixture"),
            (oracle,dax,"Oracle vs DAX")])
    return 1 if failures else 0

if __name__ == "__main__":
    raise SystemExit(main())
