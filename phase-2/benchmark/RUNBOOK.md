# SQL warehouse experiment — native runbook

**Status: native synthetic personal learning run completed; cost acceptance gate pending.** See [observed benchmark evidence](NATIVE_LEARNING_RUN_2026-12-23.md) and the [exact tagged statement sequence](native_paired_rounds.sql). A Databricks workspace/SQL warehouse authorized for this assessment is required. Use only a dedicated synthetic sandbox and confirmed no-cost or pre-approved compute. Free Edition is subject to quotas and non-commercial-use restrictions; verify suitability and system-table availability before using it for a contractor assessment. Do not start a paid trial or enter billing details for this exercise.

1. Set the current catalog to a dedicated approved sandbox. Run warehouse_benchmark.sql statement by statement. It creates only the reserved synthetic schema and two tables in that catalog. If that schema already exists with other content, pick a unique name and update all six queries. Record catalog, schema, warehouse ID/type/size, runtime/Photon configuration, UTC window, and exact count (10,000,000) plus aggregate count. Record setup CTAS and aggregate build time separately.
2. Run the EXCEPT ALL equivalence statement; preserve output showing zero differences. Compare both measures at all 160 store/category groups in each workload; retain results as CSV, not just the zero-row difference.
3. On the same SQL warehouse, disable result cache using the session setting in the setup script and verify from_result_cache=false in query history. Run the six SQL query files (14-, 90-, 365-day raw and aggregate) sequentially. Use the same warehouse, one user, no other workload. First run each is warm-up; then collect at least 5 matched repetitions per workload, alternating phase order. The exact previously executed sequence is in native_paired_rounds.sql. Note that disabling result cache does not clear file/warehouse caches. Record cold start separately, never conflate it with warm execution.
4. Export per-run query history (statement ID, UTC start/end, execution and total time, result rows, scanned rows/bytes, cache status), save raw results, and export or screenshot actual query profiles for representative baseline and optimized executions. Record operators, scan and shuffle metrics from those profiles. Calculate paired median and p95 only with adequate sample sizes; with 5 observations disclose p95 as unstable. Do not claim report-level latency improvement.
5. Execute telemetry.sql with actual warehouse ID and UTC run window. Billing usage is interval/warehouse-level; dedicate the warehouse to the experiment and disclose overlap, startup/idle/build cost and any allocations. Usage may arrive late or system tables may be inaccessible. Leave cost unavailable rather than inventing zero or per-query dollars. The price join estimates list cost, not invoice price. Redact workspace/account/user identifiers before publication.
6. Retain statement IDs, logs and screenshots only after execution. Compare the native evidence to the original local benchmark design, not to its wall-clock times (different engines, hardware, data distribution).
7. No paid service, trial or billing upgrade is required or authorized by this runbook.

Official references:
- https://docs.databricks.com/aws/en/getting-started/free-edition-limitations
- https://docs.databricks.com/aws/en/admin/system-tables/query-history
- https://docs.databricks.com/aws/en/compute/sql-warehouse/monitor/queries
- https://docs.databricks.com/aws/en/admin/system-tables

## Local supplementary experiment

python phase-2/benchmark/local_10m.py uses SQLite in memory; it may need substantial RAM (~hundreds of MB). Generates ten million deterministic synthetic rows, builds a daily aggregate, runs three matched trials per workload and asserts equality after every execution. Local data density is not identical to the native xxhash fixture. No native scan/DBU/price claim. Measured query times exclude loading and aggregate build. Three repetitions establish a basic local rehearsal, not a reliable production percentile.

## Isolated cost acceptance revision
See [isolated cost acceptance](ISOLATED_COST_ACCEPTANCE.md) for the two full workload scripts, explicit warehouse attribution, pair validator, and actual 15 local protocol tests. An approved assessment environment is required; no fresh cloud run or per-variant cost is claimed.
