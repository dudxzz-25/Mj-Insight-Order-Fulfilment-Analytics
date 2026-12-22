# Executed source cutover and rollback lab
Synthetic portfolio fixture, 22 December 2026. This is an actual local source-path switch through CSV/SQLite, with a separate structurally migrated Power BI project. It is not a native Power BI Desktop refresh or production ERP cutover.

## Reproduce
From repository root: `python 05-source-migration/cutover_lab/run_cutover.py`. Python standard library only. The script exports the legacy CSV contract and the mapped ERP compatibility views to separate folders, compares all keys and fields, atomically updates the local active-source binding, opens the new source, reruns reconciliation, then injects a shipment quantity error in a disposable copy. The defect is detected and the binding restored to legacy. The two clean CSV snapshots are expected to agree byte-for-byte because the compatibility layer restores the same contract. The physical ERP tables have different keys, names, null and date encodings.

| Gate | Actual results |
|---|---:|
| Pre-cutover checks | 4,708 / 4,708 |
| Post-cutover checks | 4,708 / 4,708 |
| New-source SQL vs previously captured native Power BI DAX | 1,800 / 1,800 |
| Scenario identity comparisons | 200 / 200 |
| Injected error | 7 failed checks correctly detected |
| Rollback checks | 4,708 / 4,708 |

![Executed cutover evidence](evidence/cutover_evidence.png)

[Execution log](evidence/execution.txt) · [Summary JSON](evidence/summary.json) · [Post-cutover detail](evidence/postcutover.csv) · [Native baseline comparison](evidence/target_sql_vs_prior_native_dax.csv) · [Injected defect evidence](evidence/injected_defect.csv) · [Rollback detail](evidence/rollback.csv)

## Power BI source variant
[Editable PBIP with the source switch](MJ_Insight_Source_Switch_PBIP.zip) derives from the published final project. Four M import expressions now read CSV compatibility exports from the parameter `pSourceFolder`. The existing transformation and types, 55 measures, four model relationships, Expected table, and 88 report files are preserved. All unchanged model properties were checked for structural equality and all report files for byte equality. Original PBIP remains unchanged. Extract the archive, open the PBIP, edit pSourceFolder to the full extracted sources/target path and refresh. Point at sources/legacy to switch back to the equivalent legacy CSV snapshot, or restore the original embedded-source project. Set gateway and credentials as required in a real project.

The before/after comparison uses executed SQL against exported data, matched to the earlier native DAX export; it does not represent a new native DAX run. Native refresh, role/filter behavior, gateway, and visual testing remain release gates. No action or credentials were required from a real client for this lab.
