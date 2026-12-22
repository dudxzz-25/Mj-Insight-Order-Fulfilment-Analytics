# Native Retail Power BI Desktop validation — 22 December 2026

The author opened the original Retail Sales Analytics PBIX and supplied the native DAX Query View results. No change to the original model is claimed.

## Baseline

| Check | Native actual | Status |
|---|---:|---|
| Sales rows | 15485 | PASS |
| Distinct sales IDs | 15485 | PASS |
| Orders | 8700 | PASS |
| Target rows | 288 | PASS |
| Revenue | 23222565.94299999 | PASS |

## Annual and matched periods

| Period | Current revenue | Prior revenue | Growth ratio | Status |
|---|---:|---:|---:|---|
| 2025 | 12682263.616 | 10540302.327000003 | 0.20321630467023286 | PASS |
| Jan–Jun 2025 | 5334149.512000003 | 4414712.018499999 | 0.20826669772503162 | PASS |

## Store and month

[Native DAX export](desktop_store_month_actual.csv) was transcribed from the author's tab-separated export by changing delimiters only. Compared with [the independent reference](store_month_reference.csv): all 288 unique store/month combinations matched, no missing or extra keys, all 576 revenue and target metric comparisons passed within the 0.0001 tolerance, zero failures. The largest floating-point revenue difference was below 0.000000001; target values matched exactly. Totals: revenue 23222565.943, target 22564455.84.

Relationship cardinalities, active directions, and proposed guarded measures still require inspection/testing. No production deployment, refresh against raw source files or model change is claimed.
