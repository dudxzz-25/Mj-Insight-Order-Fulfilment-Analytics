"""Evaluate matched whole-page benchmarks; no live Databricks connection."""
import csv, math, statistics, argparse
from collections import defaultdict
from pathlib import Path

def summarize(records):
    groups=defaultdict(lambda: {"before":{},"after":{}})
    for r in records:
        phase=r["phase"]; cache=r["cache_state"]; n=int(r["concurrency"])
        trial=r["trial"]; ms=float(r["elapsed_ms"])
        if phase not in {"before","after"} or cache not in {"cold","warm"} or n<1 or not trial or not r["workload"] or not math.isfinite(ms) or ms<=0:
            raise ValueError("Invalid benchmark record")
        key=(r["workload"],cache,n)
        if trial in groups[key][phase]: raise ValueError(f"Duplicate trial: {key}/{phase}/{trial}")
        groups[key][phase][trial]=ms
    if not groups: raise ValueError("No measured runs supplied")
    def stats(v):
        ordered=sorted(v);return statistics.median(ordered),ordered[math.ceil(.95*len(ordered))-1]
    result=[]
    for key,phases in sorted(groups.items()):
        a,b=phases["before"],phases["after"]
        if not a or set(a)!=set(b): raise ValueError(f"Unmatched trials: {key}")
        m1,p1=stats(a.values());m2,p2=stats(b.values())
        result.append((*key,len(a),m1,m2,p1,p2,100*(p1-p2)/p1,"LOW_SAMPLE" if len(a)<20 else "20_OR_MORE"))
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("measurements",type=Path);p.add_argument("--out",type=Path,default=Path("benchmark_summary.csv"));a=p.parse_args()
    with a.measurements.open(newline="",encoding="utf-8-sig") as f: result=summarize(csv.DictReader(f))
    with a.out.open("w",newline="",encoding="utf-8") as f:
        w=csv.writer(f);w.writerow(["workload","cache_state","concurrency","matched_trials","before_p50_ms","after_p50_ms","before_p95_ms","after_p95_ms","p95_reduction_pct","sample_flag"]);w.writerows(result)
