# Oracle ERP-to-DAX reconciliation

**Status: native Oracle FreeSQL 26ai and Power BI Desktop DAX export reconciled successfully: 5,400 of 5,400 pairwise checks passed.** The fixture contains 200 fictional orders across 20 scenarios. No live ERP connection or employer data is required.

## Browser validation completed

On 22 December 2026, the same 200 order fixture was reconstructed in read-only Oracle SQL CTEs, verified against the original CSV data, executed in Oracle FreeSQL 26ai, and exported. All nine metrics matched the independent fixture. See [execution evidence and SQL](freesql/README.md). Table/view creation scripts below remain unexecuted; the browser validation did not require an account or permanent objects.

## Export-to-export validation completed

On 22 December 2026 the author ran the saved order-level DAX query in Power BI Desktop and provided its complete tab-separated result (200 rows, 11 columns). It was transcribed to [dax_actual.csv](dax_actual.csv), changing only the delimiter. Original headers, numerical values, and blank values were preserved. The Oracle CSV was captured directly from Oracle FreeSQL. Neither actual result was generated from the expected fixture.

| Pairwise comparison | Passed | Failed |
|---|---:|---:|
| Oracle vs independent fixture | 1,800 | 0 |
| DAX vs independent fixture | 1,800 | 0 |
| Oracle vs DAX | 1,800 | 0 |
| Total | 5,400 | 0 |

All 200 order IDs and scenario names match across the three sources. The nine metrics were tested per order, including 10 blank FillRate values and 30 blank OTIFRate values. These are three comparisons of the same 1,800 metric values, not 5,400 distinct business scenarios. The full [reconciliation audit](reconciliation.csv) is reproducible using:

`python compare_exports.py freesql/oracle_actual.csv dax_actual.csv --out reconciliation.csv`

## Reproduce the comparison in a personal Oracle schema

1. Open a fresh personal Oracle sandbox/schema with permission to create tables and views. Do not use a production or employer database. The setup is intentionally non-destructive; run it once in a fresh schema.
2. Run [01_setup.sql](01_setup.sql) to create five dedicated MJ_UAT tables and load the same four datasets and independent expected results used in the report. The script uses explicit ANSI date literals and numeric values.
3. Run [02_reconcile.sql](02_reconcile.sql). It creates line-to-order and comparison views, checks coverage (200 source, actual, expected and matched orders), reports pass/fail counts and lists mismatches. Expected: 1,800/1,800 passed, zero failures. This is the expected outcome for the persistent-table route; the separate FreeSQL read-only route has already passed.
4. Execute [03_export_actual.sql](03_export_actual.sql) and export all 200 rows to `oracle_actual.csv` with headers, decimal point, full numeric precision (rates as fractions of 1, not percentages) and nulls as empty fields.
5. Open [MJ_Insight.pbix](../01-order-fulfilment/MJ_Insight.pbix) in Power BI Desktop. Clear filters and run [measure_query.dax](measure_query.dax) in DAX query view. Save the result as `dax_actual.csv` with the same CSV conventions. Export every row, not a visual's formatted display values.
6. Run the comparator from this directory (Python 3, standard library only):
   `python compare_exports.py oracle_actual.csv dax_actual.csv --out reconciliation.csv`
   It rejects missing, duplicate or unexpected order IDs and compares all nine measures order by order, using exact integer comparisons, strict null handling and a ratio-only absolute numeric tolerance of 1e-8. It performs three sets of 1,800 checks (Oracle vs fixture, DAX vs fixture, Oracle vs DAX); a nonzero exit status indicates a discrepancy. Preserve the exports, output audit and database version as evidence.

## Controls for a real ERP

- Confirm the measure grain and business date with the data owner. Order creation, invoicing, dispatch and actual delivery are not interchangeable.
- Use stable order-line keys. Aggregate shipments and returns independently before joining lines to avoid multiplying quantities via one-to-many joins.
- Freeze the cut-off and time zone. Here all dates are synthetic day-level values, with snapshot 20 December 2026. For operational timestamps, agree on a business timezone and use a half-open day boundary; the fixture predicate must not be applied unchanged to timestamp-level data.
- Reconcile cancellations before net commitment; distinguish delivered units from returns. Exclude fully cancelled and not-yet-due orders from OTIF.
- Test totals as ratios of sums (never an unweighted average of order ratios), and ensure undefined denominators remain BLANK/NULL.
- Investigate each mismatch at order, line and event level before modifying SQL or DAX. Re-run the fixtures following a fix.

## Two illustrative differences (synthetic, not client experience)

| Scenario | Cause | Fix | Expected |
|---|---|---|---|
| ORD-0003: full but late | A quantity-only metric incorrectly treats a late delivery as on-time | Compare event date to promised date at line grain; require all eligible lines to meet commitment | Fill rate 100%; OTIF 0% |
| ORD-0015: fully returned | Subtracting returns from gross fulfilled units can reopen an already completed order | Separate delivery fulfilment and physical returns; subtract returns only from retained units | 10 delivered, 10 returned, 0 retained, 0 open; OTIF 100% under this fixture's rules |

The two synthetic examples above are not professional experience. [Two anonymized professional discrepancy case summaries](PROFESSIONAL_CASES.md) are corroborated by contemporaneous audit records and technical documentation; the historical evidence review was completed on 22 December 2026. No production ERP query was re-run.

## Verification status
- Power BI report on synthetic data: 1,800 checks passed, as observed in the author's Desktop screenshots.
- SQLite original independent reference: 1,800 checks passed.
- Oracle-style reconciliation logic: 1,800 checks passed in a SQLite compatibility smoke test (date literals adapted, GREATEST supplied, fractional constants handled as decimal division). This does not validate Oracle execution or connectivity.
- Comparator smoke test with reference export as both inputs: passed; not evidence of actual DAX or Oracle CSV exports.
- Native Oracle FreeSQL read-only run: 1,800/1,800 passed; actual Oracle CSV independently reconciled against the fixture (1,800/1,800 passed).
- Direct Oracle CSV vs DAX CSV and DAX CSV vs fixture: 1,800/1,800 passed each; combined 5,400/5,400 across the three pairwise comparisons.
- Persistent Oracle table/view setup: not executed; the read-only FreeSQL route is sufficient to reproduce the native validation.

Reference: [Oracle SQL date literals](https://docs.oracle.com/en/database/oracle/oracle-database/26/sqlrf/Literals.html).


## QA hardening
The comparator now rejects wrong scenario identities, malformed count metrics, duplicate/missing keys and invalid ratios. Eight regression tests passed. In addition to the unchanged 5,400 metric comparisons, [scenario_identity.csv](scenario_identity.csv) records 600 scenario identity comparisons (all passed). This is metadata coverage, not an additional 600 independent scenarios. See [test log](comparator_test_results.txt).
