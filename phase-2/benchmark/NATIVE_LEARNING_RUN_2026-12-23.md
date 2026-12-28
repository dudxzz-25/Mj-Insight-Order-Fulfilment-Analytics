# Native SQL Warehouse — synthetic learning run (2026-12-23)

## Scope and provenance

This is an independently executed **personal learning experiment** on Databricks Free Edition, not a commercial deployment or a substitute for an authorized paid/enterprise workspace. All input rows were generated from numeric IDs; no client/employer data was used. No paid resources were activated. The benchmark uses the Phase 2 SQL design with a dedicated namespace, `workspace.mj_review_benchmark_20261223`, and DBSQL 2026.49 Serverless Starter Warehouse (2X-Small, serverless).

The SQL Editor's execution performance panel was inspected directly, including query details for the two final 365-day queries. Setup ran at 15:39 GMT-03; timed workloads at 15:40 GMT-03. This is native engine evidence; the separately published SQLite run stays explicitly local. Free Edition is intended for personal learning: a customer/production acceptance run must be performed in an appropriately licensed workspace.

## Data preparation and exact reconciliation

| Check | Detail fact | Daily aggregate |
|---|---:|---:|
| Physical rows | 10,000,000 | 58,400 |
| Quantity | 39,991,675 | 39,991,675 |
| Net amount (integer cents) | 501,788,267,598 | 501,788,267,598 |
| Workload/store/category result groups | 480 | 480 |

Seven native setup statements finished successfully (batch runtime shown as 12.296 s). Both source tables are Delta CTAS. The two-way `EXCEPT ALL` on workload, store, category, quantity and net cents returned **0 differing rows**. This validates 960 measure values over 480 keyed groups at the three window grains, without a floating-point tolerance. No claim of equivalence outside the specified workload.

## Controlled benchmark

Same warehouse, result-cache setting `SET use_cached_result = false`, three fixed windows (14, 90, and 365 days), six variants each run once for warm-up and five measured times, alternating raw/aggregate execution order. Every variant groups by store/category and returns 160 rows. A constant `run_tag` differentiates each statement. In total, 36 SELECTs plus one SET completed successfully (editor batch runtime 16.687 s; **not** used as individual duration).

The following values are per-statement wall-clock durations (milliseconds), read from the native execution performance panel; warm-up is excluded from medians.

| Window | Variant | Warm-up | R1 | R2 | R3 | R4 | R5 | Median | Rows read | Bytes read | Tasks |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 14 days | Detail | 645 | 393 | 434 | 367 | 1067 | 442 | 434 | 383,934 | 48.33 MB | 9 |
| 14 days | Aggregate | 485 | 335 | 343 | 496 | 312 | 316 | 335 | 2,240 | 357.01 KB | 1 |
| 90 days | Detail | 502 | 413 | 434 | 368 | 346 | 451 | 413 | 2,466,762 | 48.33 MB | 9 |
| 90 days | Aggregate | 367 | 363 | 330 | 312 | 304 | 406 | 330 | 14,400 | 357.01 KB | 1 |
| 365 days | Detail | 398 | 456 | 409 | 356 | 375 | 407 | 407 | 10,000,000 | 48.33 MB | 9 |
| 365 days | Aggregate | 346 | 644 | 298 | 365 | 310 | 304 | 310 | 58,400 | 357.01 KB | 1 |

| Workload | Median wall-clock reduction | Speedup |
|---|---:|---:|
| 14 days | 22.81% | 1.30x |
| 90 days | 20.10% | 1.25x |
| 365 days | 23.83% | 1.31x |

Rows physically materialized reduced by 99.416% (171.23x fewer). The UI bytes read decreased by approximately 99.26% if interpreted using decimal MB/KB display units; the later system-table extraction below provides the precise byte counts and actual 99.2786% reduction. Neither is a monetary saving. Every query wrote 0 B. Some aggregate individual runs were slower than their paired raw run; medians, not best-case times, are reported. The full-year profiles both reported 100% bytes read from data cache despite disabling the result cache; these are **warm-data** timings, not cold-storage or general production SLA measurements.

### Query profile comparison (365-day, R5)

| Metric | Detail | Aggregate |
|---|---:|---:|
| Native statement ID | 01f1ff00-5aa1-1a82-86df-d150a10577ad | 01f1ff00-5aa1-1a81-8aba-ac7acb4db982 |
| Total wall-clock | 407 ms | 304 ms |
| Task total time | 204 ms | 4 ms |
| Tasks time in Photon | 86% | 25% |
| Result fetching by client | 34 ms | 92 ms |
| Rows returned | 160 | 160 |
| Files read | 8 | 1 |
| Files pruned | 0 | 0 |
| Bytes spilled | 0 | 0 |
| Bytes read from cache | 100% | 100% |

This supports the pre-aggregation approach for fixed daily/store/category grains. It does not establish performance for unrestricted detail drill-through; maintain the fact table for audit, reprocess affected daily aggregates on late changes, and compare refresh/maintenance cost as well as read cost.

### Physical operator graph (native profile, same statement IDs)

The native profile graph was opened in Databricks after execution:

- Detail: Scan Table (88 ms) → partial Grouping Aggregate (83 ms) → Shuffle (2 ms) → final Grouping Aggregate (0 ms displayed) → Top K → Columnar To Row → Result Query Stage. The top-operators view attributed 50.9% of recorded operator time to scan, 48.0% to grouping, and 1.2% to shuffle (rounding). Shuffle was Photon hash partitioning on store/category; it reported 1.28K output rows, 27.14 KB local bytes written/read, 8 local blocks, 0 remote bytes, 0 bytes spilled; 16 sink partitions and one AQE read partition.
- Aggregate: Scan Table (1 ms) → Grouping Aggregate (0 ms displayed) → Top K → Columnar To Row → Result Query Stage. No Shuffle operator appeared in this actual plan. This directly shows the smaller daily aggregate simplified distributed execution in this synthetic setup.

Operator times are profile measurements, not the entire wall-clock latency; displayed zeros reflect UI precision. The native profile export button was attempted but no completed file was available; the operator and query metrics above were directly transcribed from the visible native profile. The saved query and statement IDs permit review inside the workspace.

## System-table telemetry: delayed history and billing ingestion

`SHOW SCHEMAS IN system` exposed both `query` and `billing`. At 15:43 GMT-03 the initial one-hour queries returned zero tagged history rows and no billing rows. A second unfiltered diagnostic at 18:43:53.639 UTC returned 0 history rows, null newest timestamp, and 0 matches to the two known statement IDs; billing usage also returned 0 rows.

A delayed recheck at 18:56:37.725 UTC returned **115 visible history rows**, newest start at 18:50:27.218 UTC, and both known statement IDs. The billing table still had **0 total rows** and null newest usage timestamp. A follow-up query at 15:57 GMT-03 filtered to the exact benchmark interval (18:40:00–18:41:30 UTC) and extracted the run tags. It returned **36 distinct tagged statements, 36 unique tags, six warm-up statements**, and five measured statements for each variant. The actual system-table measurements corroborate the UI timings:

| Workload | Variant | Measured runs | Median total ms | Median execution ms | Exact rows read | Exact bytes read | Produced rows | Result-cache hits |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 14 days | Detail | 5 | 434 | 247 | 383,934 | 50,680,473 | 160 | 0 |
| 14 days | Aggregate | 5 | 335 | 194 | 2,240 | 365,583 | 160 | 0 |
| 90 days | Detail | 5 | 413 | 256 | 2,466,762 | 50,680,473 | 160 | 0 |
| 90 days | Aggregate | 5 | 330 | 181 | 14,400 | 365,583 | 160 | 0 |
| 365 days | Detail | 5 | 407 | 245 | 10,000,000 | 50,680,473 | 160 | 0 |
| 365 days | Aggregate | 5 | 310 | 178 | 58,400 | 365,583 | 160 | 0 |

For each row above, the minimum and maximum read rows, read bytes and produced rows across the five observations were equal. All 30 measured statements had `from_result_cache=false` (5 false, 0 true for each variant). This does not contradict the 100% data cache shown in the actual R5 full-year profiles: data cache and query result cache are distinct. Exact byte-read reduction = **99.2786%**, approximately 138.63x fewer bytes per query. Execution-time medians differ from wall-clock medians; keep them separate.

A same-day diagnostic recheck at **19:07:12.630 UTC (16:07 GMT-03)** returned 788 visible history rows, newest start at 18:59:08.565 UTC, and both known statement IDs. The separate unfiltered billing query still returned `usage_rows=0`, `newest_usage_start=NULL`.

At the 2026-12-23 recheck, billing usage was unavailable, not zero cost. This was resolved on 2026-12-28; see the measured billing evidence below. No monetary cost saving is inferred from I/O reduction.

Use the existing [telemetry SQL](telemetry.sql) for warehouse-level usage and list-price attribution, and [tag-based query history verification](native_history_exact.sql) to reproduce the observed history stats. Retain the usage interval and applicable list-price window, and distinguish list prices from invoiced charges. Query profile metrics were captured directly from native UI; the exact bytes and cache status above were read from actual `system.query.history`. No client communication was sent.

## Billing follow-up — 2026-12-28 (native system tables)

At 08:33 GMT-03 on 2026-12-28, a fresh Databricks SQL query returned **123 visible rows** from `system.billing.usage` (newest start 2026-12-27 15:00 UTC). A second query filtered the exact original benchmark warehouse and overlapping interval 2026-12-23 18:38–18:42 UTC, joining the corresponding effective SKU price from `system.billing.list_prices`. It returned one billing record (6.932 seconds query runtime).

| Billing metric | Native result |
|---|---:|
| Usage interval (UTC) | 2026-12-23 18:00–19:00 |
| SKU | PREMIUM_SERVERLESS_SQL_COMPUTE_US_EAST_OHIO |
| Usage unit | DBU |
| Usage quantity | 1.355621111111111111 |
| Billing records | 1 |
| Rows without a matching list price | 0 |
| Currency | USD |
| Estimated list-price cost | 0.948935 |

[Captured billing row](native_billing_interval_2026-12-28.csv) and [reproduction SQL](native_billing_interval.sql) (warehouse identifier parameterized for public release). The source is the real native system table result, transcribed from the result grid. The workspace query is saved as “MJ P2 - Dec 23 benchmark billing interval”.

**Attribution boundary:** the billing record covers the entire hour, not just the four-minute requested overlap, and includes all warehouse activity during that hour (including both variants, setup, warm-up and potentially unrelated operations). It is not legitimate to present USD 0.948935 as the exact incremental cost of the benchmark alone, to divide the hour by query count, or to calculate a measured before/after monetary saving from it. This is recorded DBU consumption and estimated list-price cost of the encompassing warehouse interval, not an invoice or charge to the Free Edition account. No upgrade or paid resource was authorized or purchased. Precise before/after costs require separate non-overlapping billing intervals (or finer-grained attributable usage telemetry). The latency, I/O and equivalence comparison remains individually measured in the 36-statement history.

## Statement-level evidence

At 16:09 GMT-03, the [exact statement-level extraction SQL](native_statement_history.sql) returned all 36 tagged native executions in the UI. The resulting [36-row CSV](native_statement_history.csv) preserves each run tag, statement ID, total and execution duration, rows/bytes read, produced rows, and result-cache flag. The CSV was transcribed from the native result grid, not simulated. The [Python verifier](verify_native_history.py) was actually executed against that CSV: it checked 36 distinct tags and statement IDs, 6 warm-up plus 30 measured runs, 160 returned rows per query, and all result-cache flags false, and independently reproduced the six latency medians and I/O extrema. [Verified output](native_history_verified.json). The verification itself does not rerun the queries.

    python phase-2/benchmark/verify_native_history.py

## Reproduction

Use [native_setup_exact.sql](native_setup_exact.sql) in an isolated schema and run [native_paired_rounds.sql](native_paired_rounds.sql) ([runbook](RUNBOOK.md)) with a single warm-up and five alternating pairs per window. To reproduce this run, use fixed IDs from `range(10000000)` and the exact xxhash64 expressions, select the same grains, set result caching off, and record native per-statement metrics by tag; distinguish result caching from file/data caching. This evidence does not supersede the original Phase 1 delivery.

## Recovered visual profile evidence — 28 December 2026
[Raw full-year profile](native_profiles/mj_p2_benchmark_raw_profile.jpg) and [optimized full-year profile](native_profiles/mj_p2_benchmark_agg_profile.jpg) are actual Databricks historical screenshots of round 5 (407 ms versus 304 ms, 10,000,000 versus 58,400 read rows). The [manifest](native_profiles/manifest.json) preserves statement IDs and screenshot hashes. The 365-day optimized variant was faster in 3 of 5 matched rounds; medians improve, but individual runs vary. See exact paired deltas in native_history_verified.json. A separate [isolated billing export](isolated_billing_export.sql) and [validator](check_isolated_billing.py) implement a fail-closed protocol for equal raw and aggregate workloads in separate entire UTC hours; 7 local tests passed. This protocol is not yet executed natively. Usage must be complete, and no unrelated query/setup may occur in either interval; cost estimates include all interval overhead. Sources: [Databricks query history schema](https://docs.databricks.com/aws/en/admin/system-tables/query-history), [billing usage](https://docs.databricks.com/aws/en/admin/system-tables/billing).
