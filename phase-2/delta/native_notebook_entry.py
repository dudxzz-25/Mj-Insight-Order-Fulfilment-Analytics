"""Reproduce the native synthetic Delta parity run with exact Phase 1 fixture bytes.

Run in an authorized Databricks/Fabric Spark notebook. Clone the Phase 2 branch
and the original ecommerce-datawarehouse repository at its documented commit.
Do not pass real client data or production namespaces. This script does not
provision compute or change either Git folder.
"""
from collections import Counter
from pathlib import Path
import hashlib
import runpy
import shutil
import sys
import tempfile

GENERATOR_SHA256 = "01f2065be779ac5ea0b5d6417617dddb5c0e68ff6ca1f211f91fccb355007780"
FIXTURE_SHA256 = {
    "customers.csv": "94f2a79f4d3e7192222d3450cc5272a7841a4fcac641b3e4b15bab6e08dd2230",
    "products.csv": "76b039b1e54f1fff62fc10cf7f5bf194bc6983641ccd1a8a792ffb07fbc046aa",
    "sales.csv": "d72b92897395202158d00535a2c3c35a7c9095545ae02d336f662c63f56aa031",
}

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def run_exact(spark, project, original, namespace):
    """Call with an authenticated SparkSession, two workspace Git paths, and a dedicated existing schema.

    Example in a notebook:
        run_exact(spark, "/Workspace/Users/<you>/Mj-Insight-Order-Fulfilment-Analytics",
                  "/Workspace/Users/<you>/ecommerce-datawarehouse",
                  "approved_catalog.approved_schema")

    The original generator is never edited. The exact fixture is regenerated
    under a temporary directory; any byte mismatch stops the run.
    """
    project, original = Path(project), Path(original)
    source = original / "scripts/generate_source.py"
    if sha(source) != GENERATOR_SHA256:
        raise ValueError("Original generator hash mismatch")
    with tempfile.TemporaryDirectory(prefix="mj_p2_exact_fixture_") as directory:
        work = Path(directory)
        (work / "scripts").mkdir()
        shutil.copy2(source, work / "scripts/generate_source.py")
        runpy.run_path(str(work / "scripts/generate_source.py"))
        raw = work / "data/raw"
        for name, expected in FIXTURE_SHA256.items():
            digest = sha(raw / name)
            print(name, digest, "MATCH" if digest == expected else "MISMATCH", flush=True)
            if digest != expected:
                raise ValueError(f"Fixture bytes differ: {name}")
        sys.path.insert(0, str(project / "phase-2/delta"))
        import native_parity
        original_cases = native_parity.cases

        def progress_cases(raw_dir):
            for i, (name, batches) in enumerate(original_cases(raw_dir), 1):
                print(f"Starting {i}/23: {name}", flush=True)
                yield name, batches

        native_parity.cases = progress_cases
        try:
            results = native_parity.run(spark, namespace, raw_dir=str(raw))
        finally:
            native_parity.cases = original_cases
            sys.path.pop(0)
        print("FINAL COUNTS", dict(Counter(r["status"] for r in results)), flush=True)
        return results
