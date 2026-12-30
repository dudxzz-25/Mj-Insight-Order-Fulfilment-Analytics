"""Reproduce all local checks without connecting to Oracle, Power BI or Databricks."""
from pathlib import Path
import subprocess,sys,os
ROOT=Path(__file__).resolve().parent
def run(directory,*args):
    subprocess.run([sys.executable,*args],cwd=ROOT/directory,check=True)
if __name__=="__main__":
    run("01-order-fulfilment","validate.py","--dax-export","../02-oracle-reconciliation/dax_actual.csv")
    run("01-order-fulfilment","operational_reference.py")
    run("02-oracle-reconciliation","compare_exports.py","freesql/oracle_actual.csv","dax_actual.csv")
    run("02-oracle-reconciliation","-m","unittest","-v","test_compare_exports")
    run("03-retail-sales-analytics","-m","unittest","-v","test_reference")
    run("04-ecommerce-datawarehouse/production_reference","-m","unittest","-v","test_incremental")
    run("05-source-migration","migration_audit.py")
    run("05-source-migration","-m","unittest","-v","test_migration")
    run("06-databricks-performance","-m","unittest","-v","test_benchmark")
    run("phase-2/delta","-m","unittest","discover","-v")
    print("LOCAL QA COMPLETE — no new native engine execution claimed")
