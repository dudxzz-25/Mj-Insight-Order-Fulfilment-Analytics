# 06 — Diagnosing and optimizing a 300-million-row Databricks model

**Scenario supplied by MJ Insight:** a fact table contains 300 million rows and the report opens in 25 seconds. That is an observed symptom supplied in the question, not a benchmark I executed. No Databricks workspace, actual report, warehouse metrics, capacity configuration or credentials were provided. The following is my diagnostic and implementation plan, with reproducible measurement templates. I would not guarantee a latency or cost reduction without a controlled baseline.

## Executed supplementary local benchmark

[Measured local SQL benchmark and reproducibility evidence](local_benchmark/README.md): 1,000,000 synthetic fact rows, 58,400 aggregate rows, 20 matched warm trials for each of three time windows, 960 exact equivalence checks and no failures. This is a SQLite experiment supporting the additive-grain and comparison methodology, not a native Databricks, Spark, Power BI, DBU or cloud-cost benchmark. Original native diagnostic templates and client gates remain applicable.

![Local SQL benchmark](local_benchmark/benchmark_evidence.png)

## 1. Establish the bottleneck before changing capacity

First clarify freshness SLA, reporting grain, retention, concurrency, typical slicers, report storage mode (Import, DirectQuery, composite/hybrid), Power BI capacity, connector/driver, warehouse SKU and network path. Determine whether the 25 seconds is cold report entry, warm page navigation, initial warehouse wake-up or sustained behavior. Capture refresh latency independently from interactive latency. With Import, slow visual queries are generally served from the semantic model; Databricks may be involved in refreshing it, but is not necessarily the cause of a slow page. With DirectQuery, each report interaction can generate source queries.

Record 20 comparable repetitions per agreed page/interaction at minimum (more for reliable tail estimates), fixed user roles/filter values and a stable data snapshot. Test cold and warm runs separately, isolated and at realistic concurrency, with end-to-end page timing plus per-visual traces. Do not add overlapping visual durations or assume every visual runs serially.

| Layer | Evidence I collect | Decision |
|---|---|---|
| Report | Performance Analyzer: DAX, rendering and other time; visual query count and interactions | Slow rendering or many visuals: simplify page, reduce interactions and high-cardinality results |
| Model | DAX Studio server timings/query plans, model size/cardinality/relationships, Formula Engine versus Storage Engine | FE-heavy: rewrite measure; SE-heavy Import: optimize columns, relationships, partitions |
| Boundary | Source request timestamps/IDs, connector and capacity/network symptoms | SQL fast but report slow: investigate serialization, gateway/network, model or capacity |
| Databricks | Query History and Query Profile; queue/wake wait, compilation, execution, bytes/rows, file pruning, spill, skew, shuffle and join shape | Long scan: data layout/filtering; spill: joins/data shape or size; queue: concurrency/autoscaling |
| Refresh | Partition count, folded source predicates, actual rows read, elapsed refresh, billed usage | Full source scan: fix folding/partition filtering before increasing compute |

Trace the slowest visual via Performance Analyzer, capture the DAX and (where available) translated source SQL, then correlate Databricks statements by warehouse, principal, UTC time window and SQL text/statement ID. Keep the same filters and RLS context. Replay the representative SQL within the authorized read-only environment and examine its query profile. Run identical cold/warm groups before and after each change. Do not disable a production cache or force artificial cold starts without approval.

## 2. What I would try first in the Power BI model

1. **Report and star schema first:** reduce expensive visuals on the initial page; default to an actionable time range, disable unnecessary interactions and defer detail to drill-through. Use conformed dimensions with unique integer keys, active one-to-many relationships and single-direction filtering unless a proven business need requires otherwise. Remove unused high-cardinality text, GUIDs and timestamps from the fact, retain only needed detail columns, and move stable row transformations upstream. Inspect model size and cardinalities, not just row count.
2. **Storage-mode choice driven by measured freshness/volume.** If daily freshness is acceptable and the compressed model fits capacity, prefer Import (potentially a curated aggregate) for interactive reporting. If near-real-time detail is required, evaluate DirectQuery with source-side pruning and lightweight visuals. Composite Import aggregates + DirectQuery detail can make summary paths fast while preserving detailed drill-through; Dual dimensions only when relationships and source-group/cache behavior are verified. Hybrid incremental Import plus a real-time DirectQuery partition is another option on eligible capacity. Validate tenant/licensing, RLS behavior, aggregation hit rate, data staleness and memory before selecting.
3. **Aggregate at a declared grain.** For a sales dashboard, propose day × store × product category, only after confirming that net amount and quantity are additive at that grain and that effective category assignments are correct. Use compatible dimensions and map grouping/aggregation columns correctly in Power BI Manage aggregations. Exact distinct orders, customer counts and OTIF eligibility are not additive across arbitrary groups; route those measures to an appropriate order-grain model or detail. Verify aggregate vs detail by every supported filter and role (including RLS); never use an unsecured aggregate or average a ratio. If the fact lacks store or category, adapt the grain rather than invent columns.

```mermaid
flowchart LR
    A[Delta fact and governed dimensions] --> B[Certified detail contract]
    A --> C[Incremental daily aggregate]
    C --> D[Imported summary cache]
    B --> E[DirectQuery detail if required]
    D --> F[Power BI semantic model]
    E --> F
    F --> G[Summary page / drill-through]
```

The diagram is one candidate architecture, not a universal prescription. If the nightly Import model already satisfies freshness and capacity, a simpler design is preferable.

## 3. DAX optimization with semantic equivalence

Start with the most expensive real query, inspect FE/SE distribution, repeated scans, iterators, high-cardinality groupings, callbacks and source SQL. Simplify unnecessary FILTER over the entire fact and row-by-row arithmetic, prefer measures over calculated columns when appropriate, preserve existing filter semantics, and use variables for repeated scalar logic. Materialize authorized stable arithmetic in the source only if precision and rounding match. For example, if the currently approved sales amount is quantity × unit price × (1-discount), and the source materializes that same per-row value at the approved precision:

```dax
-- Existing logic (illustrative, not a measured bottleneck)
Net Sales Old =
SUMX(FactSales, FactSales[Quantity] * FactSales[UnitPrice] * (1 - FactSales[Discount]))

-- Proposed source-derived column, after precision reconciliation
Net Sales = SUM(FactSales[NetAmount])

Fill Rate = DIVIDE([Delivered Units], [Net Commitment])
```

The final ratio must use totals, not row averages. A replacement for FILTER with a Boolean CALCULATE predicate may need KEEPFILTERS to preserve intersection semantics; test totals, slicers, nulls and RLS before claiming equivalence. DISTINCTCOUNT might be expensive at extreme cardinality, but substituting COUNTROWS is correct only at a uniquely matching grain. OTIF needs eligible order denominators and line-level fulfilment rules, not a sum of percentages. A DAX rewrite is accepted only after identical reference results at detail/total and measured improvement in the actual query plan.

## 4. Databricks source optimization

Use read-only SQL and the query profile first. Check whether predicate pushdown is present and whether the date filter eliminates files. Check scan volume, join fan-out, skew, shuffle, spill and wait. Ensure filters use compatible types and a sargable half-open date range; avoid wrapping the filtered timestamp in a function when it prevents pruning; select only required columns. Materialize reusable joins and curated aggregates if they eliminate repeat work at justified maintenance cost. Use Delta statistics and inspect file layout; small-file compaction and clustering can improve selective scans. For compatible Delta tables, evaluate liquid clustering based on actual selective predicates and platform support, rather than setting arbitrary high-cardinality partition keys. Do not combine liquid clustering with traditional partitioning/ZORDER on the same table; for legacy partitioned tables use an appropriate supported strategy until migration is approved. Test changes on a shadow table, measure maintenance and query impact, then deploy with approval.

Warehouse tuning follows evidence: queue-heavy workloads may need concurrency/scale settings; spills may justify a larger SKU only after join/filter fixes; cold start is a separate freshness/availability decision. Evaluate serverless SQL warehouse if supported, autoscaling and auto-stop versus startup penalty, and isolate refresh from interactive users if contention warrants. Use actual query history and billable usage rather than assuming higher capacity means better cost.

[SQL diagnostic templates](diagnostics.sql) include statement review, P95 source query duration, query plan, projected aggregation, and DBU monitoring. Templates require replacing the example warehouse ID and governed table names, appropriate permissions and supported system table availability. No DDL or OPTIMIZE against a real client warehouse was executed.

## 5. Keep refresh cost low

- Refresh only new/changed data: for Import configure DateTime RangeStart/RangeEnd filters, inclusive start and exclusive end. Push filters to Databricks and verify generated source SQL; folding warnings or a full table scan are not acceptable. In a DirectQuery model, import refresh is not the same as interactive SQL cost; optimize source materializations and cache freshness separately.
- Establish retention and change windows based on observed update lateness, not arbitrary dates. A starting scenario may retain three years and refresh the latest 14 days, subject to actual SLA and late-arrival distribution. Older corrections and deletes must trigger targeted partition backfill or an approved refresh workflow, not silently fall outside the window. Use source last-modified/change logs and deletion tracking; Power BI change detection alone does not reliably cover hard deletes or arbitrary old partitions. Date-key-changing corrections may affect both old and new partitions.
- Refresh dimensions/aggregates after the committed source update; update only impacted aggregate keys/partitions using CDC-aware recomputation, including corrections and deletions. Avoid repeating a whole-table merge or rewrite each day. Schedule outside interactive peaks if possible, monitor refresh retries and avoid duplicate jobs.
- Track SQL warehouse billable DBUs by interval and warehouse, plus cloud charges where applicable, SKU effective rate, storage, operations, and capacity costs. Use dedicated run windows/tags or attributed cost when available; do not claim exact per-query costs from runtime alone. Compare total cost both before and after (interactive + refresh + maintenance). Do not trade correct history for lower cost.

Illustrative arithmetic: if 300M rows were uniformly spread over 1,095 days, a 14-day window contains approximately 3.84M rows, or 1.28% of the full logical row count. This is **not** a claim of 98.72% lower billed cost or actual bytes scanned. Real distribution, pruning, file sizes, DBUs and backfills decide the outcome.

## 6. Verification and acceptance

Use [benchmark template](benchmark_template.csv) and [benchmark evaluator](benchmark.py). A client records whole-page durations in matched before/after runs; the tool calculates median and nearest-rank P95 per phase/workload, rejects unmatched or duplicate trials, and reports regression/improvement without pretending to measure server timings. Run `python -m unittest -v test_benchmark` to verify the evaluator. [Test log](test_results.txt) contains local unit tests only, not Databricks measurements.

| Proposed gate to agree with customer | Evidence required |
|---|---|
| Correctness | Exact agreed business-key counts and additive amounts, ratio/blank tolerance, RLS and source control totals |
| Initial page | Target e.g. warm P95 <= 5 sec if feasible; compare actual old/new P95 at same filters and concurrency |
| Cold path | Separate P95 including warehouse startup, no hidden cache-only result |
| Refresh | Meets freshness window; partitions demonstrate bounded folded scans and correct backfills |
| Cost | DBU + applicable charges per comparable refresh and business day; explicit savings or approved trade-off |
| Release | Model version, captured plans/screenshots, source query IDs, regression evidence and rollback approach |

The proposed latency target is an acceptance discussion, not a measured outcome. If the bottleneck is visual rendering or capacity, source optimization alone may not help. I would present the verified diagnosis and prioritize changes by correctness risk, measured benefit and cost.

### Official references

- [Power BI Performance Analyzer](https://learn.microsoft.com/en-us/power-bi/create-reports/desktop-performance-analyzer)
- [DirectQuery guidance](https://learn.microsoft.com/en-us/power-bi/connect-data/desktop-directquery-about)
- [Azure Databricks connector](https://learn.microsoft.com/en-us/power-query/connectors/databricks-azure)
- [Incremental refresh configuration](https://learn.microsoft.com/en-us/power-bi/connect-data/incremental-refresh-configure)
- [Databricks query history system table](https://docs.databricks.com/gcp/en/admin/system-tables/query-history)
- [Databricks SQL warehouse settings for BI workloads](https://docs.databricks.com/aws/en/compute/sql-warehouse/bi-workload-settings)
- [Databricks liquid clustering](https://docs.databricks.com/aws/en/tables/clustering)

[Decision tree](DECISION_TREE.md) maps observable bottlenecks to the first experiment and explicit verification gates. It complements the SQL templates and prevents premature warehouse resizing.
