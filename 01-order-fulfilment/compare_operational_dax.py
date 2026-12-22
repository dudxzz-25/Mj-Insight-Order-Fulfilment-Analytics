"""Compare observed Power BI CSV exports with the independent reference baseline.
Uses raw decimal rate values; no fabricated DAX results are created.
"""
import argparse
import csv
import math
from pathlib import Path
from validate import normalized, parse, read, write, req

ROOT=Path(__file__).resolve().parent
def compare(reference, actual, key):
    req(len(reference)==len(actual),f"Expected {len(reference)} export rows, received {len(actual)}")
    actual_by_key={}
    for row in actual:
        label=row[key] if key else "ALL"
        req(label not in actual_by_key,f"Duplicate key: {label}")
        actual_by_key[label]=row
    audit=[]
    for ref in reference:
        label=ref["Scenario family"]
        req(label in actual_by_key,f"Missing export row: {label}")
        obs=actual_by_key[label]
        for metric,expected in ref.items():
            if metric=="Scenario family":continue
            req(metric in obs,f"Missing column: {metric}")
            e,a=parse(expected),parse(obs[metric])
            passed=(e is None and a is None) or (e is not None and a is not None and math.isclose(e,a,rel_tol=1e-8,abs_tol=1e-8))
            audit.append({"Scenario family":label,"Metric":metric,"Reference":expected,"DAX actual":obs[metric],"Status":"PASS" if passed else "FAIL"})
    return audit
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--totals",type=Path,required=True)
    parser.add_argument("--families",type=Path,required=True)
    args=parser.parse_args()
    ref=read(ROOT/"results/operational_reference.csv")
    audit=compare([r for r in ref if r["Scenario family"]=="ALL"],[normalized(r) for r in read(args.totals)],None)
    audit+=compare([r for r in ref if r["Scenario family"]!="ALL"],[normalized(r) for r in read(args.families)],"Scenario Family")
    write(ROOT/"results/operational_expected_vs_dax.csv",audit)
    failed=sum(r["Status"]=="FAIL" for r in audit)
    print(f"Actual DAX export comparisons: {len(audit)}; failures: {failed}")
    req(failed==0,"Inspect operational_expected_vs_dax.csv for differences.")
if __name__=="__main__": main()
