# Performance triage | 25-second opening

Use the supplied 25 s symptom only as a starting point. Agree a fixed snapshot, filters, roles, concurrency level and end-to-end timing definition. Capture cold/warm before and after separately. No observed timings are asserted beyond the question.

| Conditional finding | First action | Verification |
|---|---|---|
| Visual rendering / other duration dominates | Reduce page visuals, detail and interaction count | Same-filter end-to-end load, visual durations, preserved usability |
| Import DAX formula engine dominates | Inspect expensive iterators/context transitions, equivalent measure rewrite | Server timings, per-key and total parity |
| Import storage engine dominates | Check high-cardinality columns, model size, relationships, summary tables | Compressed size, scan times, equivalent filter results |
| DirectQuery source SQL scans too much | Verify folded half-open date predicates, selective columns, plan, pruning, layouts | Query Profile bytes/rows and result parity |
| Source SQL spends time in joins/shuffles/spill | Inspect grain/fan-out, statistics, selective predicates, materialization before resizing | Spill/shuffle, execution time, scanned records and correct outputs |
| Source SQL queues / starts cold | Measure concurrency and startup, tune warehouse size/scale/auto-stop with approval | Queue and warm/cold P95, billable usage |
| SQL is fast but Power BI remains slow | Check connector, capacity, gateway/network and result transfer | Matched source and whole-page timing |
| Refresh scans all history | Verify partition folding and late-arrival policy; target changed partitions | Partition rows, refresh elapsed and usage, deletion/correction coverage |

Choose one change at a time, preserve rollback, test correctness before performance, and accept only an improvement measured at the agreed workload. Assess interactive and refresh plus data-maintenance cost jointly. A low sample flag is a signal to collect more repetitions, not approval of an SLA.
