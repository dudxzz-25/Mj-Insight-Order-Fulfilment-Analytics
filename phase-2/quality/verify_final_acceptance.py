"""Replay the final user-captured measure evidence and verify screenshot byte integrity."""
import csv
import hashlib
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
P=ROOT/"phase-2"
sys.path.insert(0,str(P/"qa"))
from qa import run

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    a=P/"measure-audit"
    raw=a/"extended_native_clipboard_2026-12-28.tsv"
    actual=a/"extended_native_actual.csv"
    with raw.open(encoding="utf-8-sig",newline="") as f: original=list(csv.reader(f,delimiter="\t"))
    original[0]=[v.strip("[]") for v in original[0]]
    with actual.open(encoding="utf-8-sig",newline="") as f: normalized=list(csv.reader(f))
    assert original==normalized and len(normalized)==516 and all(len(row)==57 for row in normalized)
    assert original[0]==["Scope","Key"]+[f"M{i:03d}" for i in range(1,56)]
    assert len({tuple(row[:2]) for row in normalized[1:]})==515
    status=json.loads((a/"extended_native_status.json").read_text())
    assert status["raw_sha256"]==sha(raw) and status["actual_sha256"]==sha(actual)
    case=json.loads((a/"extended_native_config.json").read_text())["cases"][0]
    result,details=run(case,ROOT)
    assert result["expected_sha256"]==status["expected_sha256"]
    assert result["passed"]==28325 and result["failed"]==0
    blank=sum(row["expected"]==row["actual"]=="" for row in details)
    assert blank==419
    d=P/"source-refresh"/"native_screenshots"/"legacy_target_2026-12-28"
    manifest=json.loads((d/"manifest.json").read_text())
    assert len(manifest["files"])==12 and len(manifest["private_parameter_and_preview_observations"])==4
    assert {(r["source"],r["page"]) for r in manifest["files"]}=={(src,page) for src in ("legacy","target") for page in ("executive_overview","fulfilment_analysis","service_level","cancellations_returns","uat_requested","uat_supporting")}
    assert all(sha(d/r["file"])==r["sha256"] and (d/r["file"]).stat().st_size==r["bytes"] for r in manifest["files"])
    src=json.loads((P/"source-refresh"/"native_evidence"/"summary.json").read_text())
    assert sum(r["passed"] for r in src)==5200 and sum(r["failed"] for r in src)==0
    print(json.dumps({"status":"PASS_CAPTURED_EVIDENCE_INTEGRITY","extended_native_cells_passed":result["passed"],"extended_native_cells_failed":result["failed"],"matching_blanks":blank,"legacy_target_screenshot_hashes_verified":12,"source_refresh_prior_captured_passed":5200,"qualification":"Local replay of user-captured Power BI exports and screenshot integrity; no fresh live engine, timing or isolated billing test."},indent=2))
if __name__=="__main__":main()
