"""Validate an exported tagged system.query.history CSV and reproduce medians.

Run: python phase-2/benchmark/verify_native_history.py
Optional path argument allows verification of a fresh export with the same tags.
No Databricks connection is made. This checks the captured telemetry, not execution.
"""
from __future__ import annotations
import csv
import json
import re
import sys
from pathlib import Path
from statistics import median

FIELDS = ["tag", "statement_id", "total_duration_ms", "execution_duration_ms",
          "read_rows", "read_bytes", "produced_rows", "from_result_cache"]
WINDOWS = ("14d", "90d", "365d")
VARIANTS = ("raw", "agg")
ROUNDS = ("warmup", "r1", "r2", "r3", "r4", "r5")

def require(condition, message):
    if not condition:
        raise ValueError(message)

def summarize(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        require(reader.fieldnames == FIELDS, "Unexpected CSV header")
        rows = list(reader)
    expected = {f"mj_p2_{r}_{w}_{v}" for r in ROUNDS for w in WINDOWS for v in VARIANTS}
    require(len(rows) == 36 and {r["tag"] for r in rows} == expected,
            "Expected exactly 36 unique run tags")
    require(len({r["statement_id"] for r in rows}) == 36, "Duplicate statement IDs")
    for r in rows:
        require(re.fullmatch(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", r["statement_id"]),
                f"Malformed statement ID for {r['tag']}")
        require(r["from_result_cache"].lower() == "false", f"Result cache hit: {r['tag']}")
        for field in FIELDS[2:7]:
            require(r[field].isdigit(), f"Invalid {field}: {r['tag']}")
            r[field] = int(r[field])
        require(0 < r["execution_duration_ms"] <= r["total_duration_ms"],f"Invalid timing: {r['tag']}")
        require(r["read_rows"] > 0 and r["read_bytes"] > 0,f"Missing scan metrics: {r['tag']}")
        require(r["produced_rows"] == 160, f"Unexpected output grain: {r['tag']}")
    output = {"tagged_runs": 36, "warmup_runs": 6, "measured_runs": 30, "windows": {}}
    for w in WINDOWS:
        variants = {}
        for v in VARIANTS:
            group = [r for r in rows if r["tag"].endswith(f"_{w}_{v}") and "_warmup_" not in r["tag"]]
            require(len(group) == 5, f"Five measured runs required: {w}/{v}")
            variants[v] = {
                "measured_runs": len(group),
                "median_total_ms": median(r["total_duration_ms"] for r in group),
                "median_execution_ms": median(r["execution_duration_ms"] for r in group),
                "read_rows_min": min(r["read_rows"] for r in group),
                "read_rows_max": max(r["read_rows"] for r in group),
                "read_bytes_min": min(r["read_bytes"] for r in group),
                "read_bytes_max": max(r["read_bytes"] for r in group),
                "result_cache_hits": 0,
            }
        raw, agg = variants["raw"], variants["agg"]
        expected_raw={"14d":383934,"90d":2466762,"365d":10000000}[w]
        expected_agg={"14d":2240,"90d":14400,"365d":58400}[w]
        for stat,count in ((raw,expected_raw),(agg,expected_agg)):
            require(stat["read_rows_min"] == stat["read_rows_max"] == count,f"Unexpected scan count: {w}")
        indexed={r["tag"]:r for r in rows}
        pairs=[(indexed[f"mj_p2_{round}_{w}_raw"],indexed[f"mj_p2_{round}_{w}_agg"]) for round in ROUNDS[1:]]
        variants["paired_total_ms_delta"]=[a["total_duration_ms"]-b["total_duration_ms"] for a,b in pairs]
        variants["pairs_optimized_faster"]=sum(a["total_duration_ms"]>b["total_duration_ms"] for a,b in pairs)
        variants["raw_total_ms"]=[a["total_duration_ms"] for a,b in pairs]
        variants["agg_total_ms"]=[b["total_duration_ms"] for a,b in pairs]
        variants["read_rows_reduction_percent"]=round(100*(1-expected_agg/expected_raw),4)
        variants["read_bytes_reduction_percent"]=round(100*(1-agg["read_bytes_max"]/raw["read_bytes_max"]),4)
        require(raw["median_total_ms"] > 0, "Raw median must be positive")
        variants["total_duration_reduction_percent"] = round(
            100 * (1 - agg["median_total_ms"] / raw["median_total_ms"]), 4)
        output["windows"][w] = variants
    return output

if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("native_statement_history.csv")
    print(json.dumps(summarize(path), indent=2))
