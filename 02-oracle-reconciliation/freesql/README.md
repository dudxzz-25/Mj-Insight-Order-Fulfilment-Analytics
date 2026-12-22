# Native Oracle FreeSQL execution evidence

Execution date: 22 December 2026. Environment: Oracle FreeSQL, database selector 26ai. Only synthetic data was used. No live ERP, employer connection or permanent tables were accessed or created.

The browser-friendly SQL reconstructs the 20 fixture seeds across ten order scales using CTEs and JSON_TABLE. The reconstructed order IDs, creation and promised dates, line IDs and quantities, cancellation dates, delivery and return events, and nine expected metrics were verified against the original CSVs. Business logic uses native Oracle date arithmetic, GREATEST, NULLIF and null-aware comparisons. Customer and SKU identifiers and event IDs not used by the nine metrics are omitted.

## Observed results

| Validation | Result |
|---|---:|
| Orders checked | 200 |
| Metric comparisons | 1,800 |
| Passed | 1,800 |
| Failed | 0 |
| Pass rate | 100% |
| Exported Oracle rows | 200 |
| Offline Oracle export vs independent fixture | 1,800 / 1,800 passed |

| Operational KPI | Oracle result |
|---|---:|
| Ordered units | 11,000 |
| Cancelled units | 1,045 |
| Shipped units | 7,920 |
| Open units | 2,035 |
| Returned units | 715 |
| Eligible orders | 170 |
| OTIF orders | 100 |
| Fill rate | 79.56% |
| OTIF rate | 58.82% |

All displayed totals agree with the previously observed Power BI report. The native Oracle CSV is an independent export, not generated from the expected fixture.

## Reproduce

Open [Oracle FreeSQL](https://freesql.com/) and execute each file separately in the worksheet:

- [01_summary.sql](01_summary.sql): count all checks and pass/fail.
- [02_totals.sql](02_totals.sql): calculate aggregate KPIs.
- [03_export.sql](03_export.sql): return one row for each order and export as CSV.

Evidence: [native Oracle CSV](oracle_actual.csv) and [offline audit against the independent expected fixture](oracle_vs_fixture.csv).

## Scope and limitations

Nine business measures were validated (five requested plus four supporting). This is not a claim that all 55 DAX measures were individually reconciled, nor a connection to an actual ERP. Power BI screenshots demonstrated 1,800 passing checks; the author subsequently provided the actual DAX query results. [Direct Oracle-vs-DAX and fixture reconciliation](../reconciliation.csv) passed all 5,400 pairwise checks. The original persistent-table setup scripts are not yet executed in an authenticated schema.
