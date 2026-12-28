"""Compare two independent observed UTC warehouse billing intervals. Never infer DBU from duration."""
import argparse
import hashlib
import json
from decimal import Decimal
from pathlib import Path
from check_isolated_billing import read, ts, verify

def compare(raw, agg, warehouse_id):
    if not warehouse_id or not isinstance(warehouse_id,str):
        raise ValueError("One observed warehouse identifier is required")
    outputs=[]
    for variant, evidence in (("raw",raw),("agg",agg)):
        for kind in ("activity","billing"):
            records=evidence[kind]
            if not records or any(row.get("warehouse_id")!=warehouse_id for row in records):
                raise ValueError("Missing or mismatched observed warehouse identifier")
        outputs.append(verify(variant,evidence["start"],evidence["end"],evidence["activity"],evidence["billing"]))
    if max(ts(raw["start"]),ts(agg["start"]))<min(ts(raw["end"]),ts(agg["end"])):
        raise ValueError("The variant intervals overlap")
    for kind,key in (("activity","statement_id"),("billing","record_id")):
        if {r[key] for r in raw[kind]} & {r[key] for r in agg[kind]}:
            raise ValueError("Reused native evidence IDs")
    base,optimized=outputs
    cost0,cost1=map(Decimal,(base["estimated_interval_list_price_usd"],optimized["estimated_interval_list_price_usd"]))
    dbu0,dbu1=map(Decimal,(base["dbu"],optimized["dbu"]))
    return {"status":"PASS_ISOLATED_INTERVAL_EVIDENCE","raw":base,"agg":optimized,
            "dbu_delta_raw_minus_agg":str(dbu0-dbu1),
            "list_price_delta_raw_minus_agg_usd":str(cost0-cost1),
            "list_price_reduction_percent":str((cost0-cost1)/cost0*100) if cost0 else None,
            "qualification":"Observed interval differences for two equally sized workloads; includes startup/idle and warmup, not causal savings or invoice amounts. Verify unchanged warehouse configuration and no unrelated activity."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest",type=Path)
    args=p.parse_args()
    cfg=json.loads(args.manifest.read_text())
    root=args.manifest.parent
    evidence={}
    hashes={}
    for variant in ("raw","agg"):
        record=cfg[variant]
        evidence[variant]={"start":record["start"],"end":record["end"]}
        for kind in ("activity","billing"):
            path=root/record[kind]
            evidence[variant][kind]=read(path)
            hashes[f"{variant}_{kind}"]=hashlib.sha256(path.read_bytes()).hexdigest()
    result=compare(evidence["raw"],evidence["agg"],cfg["warehouse_id"])
    result["input_sha256"]=hashes
    print(json.dumps(result,indent=2))

if __name__=="__main__":main()
