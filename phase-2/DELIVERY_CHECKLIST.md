# Phase 2 — delivery and acceptance index
**Assessment candidate | 28 December 2026 | Synthetic data only**

**30 December follow-up:** [Product category history](delta/PRODUCT_HISTORY.md) and [operating limitations](delta/OPERATIONS.md) address the final written review. New code has local regression evidence; new native execution remains pending. Prior acceptance results below are retained as historical evidence.

The eight requested items are implemented on the separate `phase-2-final-acceptance` branch (retaining `phase-2-quality-review` and `phase-2-technical-review`). This index maps the requested deliverables to the source, real execution evidence and remaining environmental acceptance gates. The first submission is preserved on `main`. No client or employer data, credentials, booked pilot, or paid cloud resources are included.

| Request | Evidence and implementation | Assessment outcome / qualification |
|---|---|---|
| 01. Reusable test kit and Retail example | [QA kit](qa/qa.py), [configuration](qa/examples.json), [client-readable report](qa/evidence/report.html) | 29 unit tests; 4,176/4,176 comparisons across captured Power BI/ERP fixtures and retail examples. |
| 02. All measures on six pages | [55-measure inventory](measure-audit/measure_inventory.csv), [native DAX](measure-audit/all_report_measures.dax), [native acceptance](measure-audit/NATIVE_ACCEPTANCE_2026-12-28.md) | 49 directly used, one indirect, five unreferenced by the report dependency closure; 28,325/28,325 actual DAX cells across 515 scopes for all 55 measures (supersedes overlapping 10,143 direct comparisons). Not every possible visual interaction. |
| 03. Delta warehouse | [PySpark/SQL loader](delta/delta_loader.py), [native 23-scenario parity](delta/NATIVE_PARITY_2026-12-23.md) | 23/23 native tests, including MERGE, SCD2, late and deleted sales, replay, and rollback. |
| 04. SQL warehouse performance ≥10M rows | [Actual profiles, workload and cost evidence](benchmark/NATIVE_LEARNING_RUN_2026-12-23.md), [system-table telemetry](benchmark/native_history_verified.json), [billing interval CSV](benchmark/native_billing_interval_2026-12-28.csv) | 10,000,000 fact rows; 960 equivalent values; 36 statement histories matched; 20.10–23.83% median elapsed reduction in measured warm-data workloads. 1.355621 DBU actual shared interval, USD 0.948935 estimated list-price equivalent, not billed or per-query cost. [Isolated protocol](benchmark/ISOLATED_COST_ACCEPTANCE.md), 15 local tests; independent usage not measured. |
| 05. Desktop refresh after source switch | [Source-switch project](models/05_Source_Switch_PBIP.zip), [comparison report](source-refresh/native_evidence/report.html), [method](source-refresh/README.md) | 5,200/5,200 native comparisons (1,800 measures and 800 imported source markers for each source). Distinct legacy and target exports; 12 before/after page screenshots and four private parameter/preview observations corroborate both loads; exact timings and Desktop build not captured. |
| 06. Regional RLS and targets | [Editable project](models/06_RLS_PBIP.zip), [role evidence](rls/screenshot_evidence/report.html), [method and constraints](rls/README.md) | Five regional roles plus deny-all; 17,280/17,280 local checks and 720/720 screenshot-derived Desktop View As checks. All six original screenshots recovered; additional 93,807 local role-union checks pass. Direct role-aware export and Service Viewer tests not executed. Shared dimension exposure requires separate client entitlement decision. |
| 07. Incremental refresh, folding, old partitions | [Editable project](models/07_Incremental_Refresh_PBIP.zip), [policy and native query history](incremental-refresh/README.md), [historical correction lab](incremental-refresh/partition_results.json) | Native Power Query folding for January and February 2025 (529 and 522 rows). 864/864 native Desktop and 864/864 Databricks references; 36-month archive/3-month refresh policy; 13/13 local lifecycle tests and 11/11 historical repair planner tests; screenshots and native connector profiles included. Service-side partition execution remains untested. |
| 08. Detailed pilot | [Blank templates and pricing](pilot/README.md) | Base USD 1,050 / 5 business days. Any individual option +USD 420 / +2 days; all three USD 2,310 / 11 days. Proposal only, subject to client approval and access. |

## Downloadable editable Power BI projects
Extract the archives before opening their `.pbip` file in Power BI Desktop. Do not open or overwrite the original Phase 1 project.

- **05 — Source switch:** set `pSourceFolder` to the absolute extracted `sources/legacy` or `sources/target` directory, apply and refresh; use `Source_Refresh_Audit.dax`. The archive contains both synthetic CSV sets and source markers. A pre-existing Windows path in the parameter is a placeholder, not a dependency on the author's machine.
- **06 — RLS:** self-contained embedded synthetic retail fixture, five regional roles in English plus deny-all, native visual QA page. Use Modeling > View as, one role at a time. Do not give end users edit/build access as a substitute for enforcing viewer authorization.
- **07 — Incremental refresh:** configure an authorized Databricks host/warehouse path, catalog and schema, and create the documented compatible timestamp view in the authorized sandbox. The other dimensions and targets are embedded. The archived parameters deliberately contain placeholders, not the author's account details. Use the documented half-open filter and fixed calendar; policy execution in Service needs authorized access.

## Repeat the audit offline
From the repository root, run each command below using Python 3.10+:

```
python -m unittest discover -s phase-2/qa -v
python -m unittest discover -s phase-2/measure-audit -v
python -m unittest discover -s phase-2/delta -v
python phase-2/source-refresh/test_contract.py
python phase-2/qa/qa.py phase-2/qa/examples.json --out replay/01
python phase-2/qa/qa.py phase-2/measure-audit/native_config.json --out replay/02
python phase-2/qa/qa.py phase-2/measure-audit/extended_native_config.json --out replay/02-extended
python phase-2/quality/verify_final_acceptance.py
python phase-2/qa/qa.py phase-2/source-refresh/native_config.json --out replay/05
python phase-2/qa/qa.py phase-2/rls/local_config.json --out replay/06-local
python phase-2/qa/qa.py phase-2/rls/screenshot_config.json --out replay/06-desktop
python phase-2/qa/qa.py phase-2/incremental-refresh/databricks_config.json --out replay/07-db
python phase-2/qa/qa.py phase-2/incremental-refresh/desktop_config.json --out replay/07-desktop
```

All seven comparator runs were re-executed successfully on 28 December (captured inputs, not new live engine runs). Real platform observations and independent local simulations are kept separate in the corresponding reports. A passed comparator is not proof of a new client environment or Service deployment. The native Free Edition experiments are personal synthetic learning exercises, not commercial production workloads. Record acceptance of any remaining evidence in an authorized client workspace; no account transfer, price commitment or production deployment has been made.

**Final acceptance revision:** [detailed evidence and limitations](quality/README.md). No new cloud execution is inferred from the historical captures.
