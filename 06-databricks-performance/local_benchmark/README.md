# Measured local SQL optimization experiment
A reproducible experiment supporting the performance methodology, not a native Databricks benchmark. SQLite 3.55.0, Linux x86-64, Python 3.12.16; one million deterministic synthetic fact rows, 58,400 materialized daily/store/category rows, 20 matched warm trials per workload, single connection. Raw baseline aggregates fact rows; optimized path aggregates the materialized daily data with a date/store index. Both use the same filter, same grouping and exact integer measures. The optimized path combines preaggregation and indexing; the experiment does not isolate each contribution. Data is in memory; no cold, concurrent or network tests.

| Workload | Raw P95 | Aggregate P95 | Local reduction |
|---|---:|---:|---:|
| 14 days | 42.59 ms | 0.56 ms | 98.68% |
| 90 days | 131.93 ms | 4.22 ms | 96.80% |
| 365 days | 371.59 ms | 14.71 ms | 96.04% |

**960 exact amount and quantity equivalence checks passed** (all 160 store/category groups across three workloads and two metrics); every timed result was also matched to the baseline. Aggregate build took 0.556 s locally and is not included in interactive query timing.

![Measured local benchmark](benchmark_evidence.png)

[Raw timing samples](measurements.csv) · [P50/P95 summary](summary.csv) · [All grouped equivalence checks](equivalence.csv) · [Engine metadata and query plans](metadata.json) · [Execution log](execution.txt)

Reproduce with `python 06-databricks-performance/local_benchmark/run.py` from repository root; wall-clock results vary by machine. The existing benchmark evaluator calculates matched P50/P95. This tests the additive grain and repeatable comparison approach in a local SQL engine. It does not estimate Spark/Delta pruning, DBUs, warehouse latency, Power BI rendering, distinct count semantics or the 300-million-row client workload. A native Databricks environment was not available; the original Databricks diagnostics and acceptance plan remain unchanged and must be used for the client-specific benchmark.
