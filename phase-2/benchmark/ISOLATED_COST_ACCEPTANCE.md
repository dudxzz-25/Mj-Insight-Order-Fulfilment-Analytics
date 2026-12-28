# Cost attribution acceptance — ready to execute, not yet measured

The existing native learning experiment used a single SQL warehouse and both variants shared one usage record on 23 December 2026, 18:00–19:00 UTC. That record reports **1.355621111111111111 DBU** and an estimated **USD 0.948935** at list price. It cannot identify the monetary cost of either variant separately. Measured reductions in elapsed time (20.10–23.83% across three window medians) and bytes scanned (99.28%) are genuine workload-performance observations, not monetary savings.

## No additional paid or commercial Free Edition compute

No new cloud executions were performed for the acceptance revision. Databricks Free Edition is intended for personal, academic and not-for-profit use; its published limitations include one 2X-Small SQL warehouse. An approved assessment workspace or explicit suitable entitlement is needed for a new contractor-assessment cost test. The original synthetic personal learning evidence is retained for reference, not represented as a client production workload. No subscription, billing account, trial or paid compute was activated.

Official references checked 28 December 2026:
- [Free Edition terms](https://www.databricks.com/legal/databricks-free-edition)
- [Free Edition limits](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations)
- [Billable usage table](https://docs.databricks.com/aws/en/admin/system-tables/billing)

## Executable acceptance procedure

1. In an authorized assessment sandbox, create the original synthetic 10M-row tables and document configuration, warehouse identity, size and data snapshot. Do not change either table between runs. Prepare both SQL files by replacing the same schema placeholder in each. Configure result caching off before each interval, and verify every statement history row reports no result-cache hit. Record setup and aggregate maintenance separately.
2. Use the same warehouse and settings, two nonoverlapping whole UTC billing hours, and comparable starting conditions. Execute only [raw 18-statement workload](isolated_raw.sql) in one hour and [aggregate 18-statement workload](isolated_agg.sql) in the other. Each is three warmups plus five repetitions per date window. For each variant, capture elapsed times, resource scans, and result equality. Do not execute setup or telemetry into either interval; no unrelated warehouse activity, no duplicate runs. Let the usual auto-stop policy apply and record start/idle overhead. If a run crosses a boundary, repeat in a new exclusive window.
3. After both hours close and usage/history have settled, export [activity and usage](isolated_billing_export.sql) for each interval. Use the same warehouse ID in all four original exports; a failed permission check or absent telemetry is a blocked result, not zero cost.
4. Prepare this manifest locally (replace values; the dates below are illustrative, **not actual test records**):

```json
{
  "warehouse_id": "REPLACE_WITH_OBSERVED_WAREHOUSE_ID",
  "raw": {
    "start": "2026-01-01T08:00:00Z", "end": "2026-01-01T09:00:00Z",
    "activity": "raw_activity.csv", "billing": "raw_billing.csv"
  },
  "agg": {
    "start": "2026-01-01T09:00:00Z", "end": "2026-01-01T10:00:00Z",
    "activity": "agg_activity.csv", "billing": "agg_billing.csv"
  }
}
```

Run from repository root:

```sh
python phase-2/benchmark/compare_isolated_billing.py /path/to/observed-manifest.json
python -m unittest discover -s phase-2/benchmark -p 'test*isolated_billing.py' -v
```

The comparator rejects missing/extra/cached/mixed statements, overlapping intervals, duplicate record or statement IDs, mismatched warehouses, absent usage or ambiguous prices. It hashes the four inputs and returns observed DBU and list-price differences only after passing. It does not prove unchanged compute settings, data equality, or complete ingestion independently; preserve configuration, equivalence results and telemetry freshness separately. Overhead and price estimates remain interval-level rather than invoice amounts. Repeated alternating independent intervals are preferable for a stable cost conclusion. The 15 executed **local unit tests** exercise both single-interval and pair validators with synthetic test records, not real billing exports.

**Acceptance gate:** isolated monetary comparison is NOT MEASURED. The captured shared interval remains the only actual cost reference.
