# Quality revision — 28 December 2026

This revision improves the delivered Phase 2 assessment without replacing original projects, prior native evidence, or the preceding review branch. All inputs are synthetic. No email, paid service, production deployment, or client access is implied.

## Executed in this revision

| Challenge | Improvement and evidence |
|---|---|
| 01 | QA 2.1.0: strict JSON/config/schema checks, normalized mapping uniqueness, same-file and hardlink protection, fail-closed input errors, escaped discrepancy report, hash/version manifest; 29 unit tests. [Seven replay sets](qa_replay_summary.json): 22,687/22,687 existing comparisons, unchanged summaries. |
| 02 | Corrected pre-export status using exact evidence hashes; original 10,143 native cells retained. New 55-measure fixture, 515 scopes (28,325 expected cells), including scenario/customer intersections; eight inventory and local contract tests passed. [Extended status](../measure-audit/extended_status.json) expressly identifies native extension as pending. |
| 03 | Preserved native-validated Delta loader; re-executed 10 normalization/SQL contract tests. [Operations and recovery contract](../delta/OPERATIONS.md) adds sequencing, replay/rollback, publication and controls. Previous actual 23/23 native parity remains authoritative. |
| 04 | Recovered exact original [raw and optimized profiles](../benchmark/native_profiles/manifest.json); updated [native verifier](../benchmark/native_history_verified.json) with paired deltas, scan checks and variability. Added isolated DBU cost verification protocol and seven executed unit tests (not new native billing runs). |
| 05 | [Direct cutover reconciliation](../source-refresh/cutover_direct_results.json) confirms all 1,800 KPI values unchanged in the two independently exported native datasets after 5,200 fixture checks; retained actual [loaded dashboard](../source-refresh/native_screenshots/refreshed_overview.webp). Structural test passed. Optional rollback gate provided, not executed in Desktop. |
| 06 | Recovered all six original View As screenshots, [manifest](../rls/native_screenshots/manifest.json). All 63 nonempty role unions over 24 months: [93,807 checks pass](../rls/role_union_results.json), based on the roles in the actual PBIP ZIP and separate store-month reference. This is local simulation, not native impersonation. The original 720 native screenshot-derived checks still pass. |
| 07 | [Two native connector query profiles](../incremental-refresh/native_profiles/manifest.json) plus both [actual Desktop policy screenshots](../incremental-refresh/native_screenshots/manifest.json). New historical remediation planner produces reviewed partition-specific proposed TMSL from actual supplied partition metadata, fails closed for invalid/out-of-retention changes; 11 tests passed. Original 13 local lifecycle tests and native folding remain separate evidence. |
| 08 | All eight scope combinations generated and arithmetically validated in [scope options](../pilot/scope_options.csv). Blank editable templates and base scope unchanged. |

## Remaining assessment gates

- Cost: actual system billing table showed USD 0.948935 estimated list price for one shared benchmark warehouse hour, not isolated costs per variant. For independent before/after cost, execute the separate comparable workload windows under authorized compute and wait for usage telemetry. Do not estimate variant savings from elapsed time or bytes.
- Source switch: native DAX imports and source-specific per-table markers prove both refreshes, but separate parameter and successful refresh screenshots for each source are missing. Record exact Desktop version and timing, and optionally validate an independently captured rollback.
- Additional all-measure DAX suite: the assessment's 49 directly used measures have actual native coverage; the newly prepared 55-measure extended audit is independent expected evidence only and requires its own native export. Never use expected as actual.
- Power BI Service: actual Viewer identities and physical policy-created partitions have not been tested. Do not present local union or partition laboratory results as Service proof. No paid capacity is needed for the original synthetic assessment evidence.

## Replay commands

From the repository root, the standard-library commands in the delivery checklist regenerate the original reconciliations. The per-set replay manifests describe the full outputs generated during the checks; the compact committed replay folders retain summary, HTML and manifest, not duplicate detailed cell CSVs.

```sh
python -m unittest discover -s phase-2/qa -v
python -m unittest discover -s phase-2/measure-audit -v
python -m unittest discover -s phase-2/delta -p test_delta_loader.py -v
python -m unittest discover -s phase-2/benchmark -p test_isolated_billing.py -v
python -m unittest discover -s phase-2/incremental-refresh -p test_historical_repair.py -v
python phase-2/measure-audit/build_extended_audit.py
python phase-2/benchmark/verify_native_history.py
python phase-2/source-refresh/test_contract.py
python phase-2/source-refresh/cutover_reconcile.py
python phase-2/rls/test_role_union.py ../retail_reference/data/raw "../retail_reference/Retail Sales Analytics.SemanticModel"
python phase-2/pilot/scope_options.py
```

Capture provenance and SHA-256 are provided in screenshot manifests. Native results are dated to the original executions. The new local runs validate captured data and contracts, not a fresh Databricks Spark/SQL benchmark or new Desktop engine run.
