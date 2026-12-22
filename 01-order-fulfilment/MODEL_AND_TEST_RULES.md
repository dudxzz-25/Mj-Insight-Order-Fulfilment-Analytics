# Order Fulfilment — Metric Reconciliation & UAT Test Pack

Technical assessment preparation for a Power BI delivery engagement. All data is fictional. No employer data, company names, credentials or customer information are included.

**Status:** SQLite reference, native Power BI Desktop DAX export, and native Oracle FreeSQL export reconciled on the synthetic 200-order fixture. The exact original Power BI files and screenshots are preserved; the reviewer can reproduce the refresh. Native results are documented in the repository reconciliation folder; reference SQL is not DAX execution.

## 1. Scope and business rules

The model represents a single operational snapshot at the end of **20 December 2026**, using calendar dates rather than timestamps. Every order has been created by that cutoff. Some orders have future promises and some events occur after the cutoff; these events must not enter any snapshot metric.

The 200 orders cover 20 designed edge cases, each instantiated ten times at different quantity scales. This is a deliberately controlled regression suite, not a representative statistical sample of any business. A split fulfilment can be represented by multiple lines and/or multiple delivery events against a line.

| Measure | Definition |
|---|---|
| Ordered Quantity | Original order-line quantity, including cancelled units. |
| Cancelled Quantity | Cancelled quantity effective by the snapshot. |
| Shipped Quantity | Gross successfully delivered quantity by the snapshot; delivery is the completion event in this synthetic model. |
| Open Quantity | Sum across lines of max(original − cancelled − gross delivered, 0). |
| Fill Rate | Gross delivered divided by original minus cancelled quantity, computed as a ratio of sums. Blank for zero denominator. |
| Returned Quantity | Quantity physically returned by the snapshot. |
| Net Retained Quantity | Gross delivered minus returned quantity (supplementary). |
| On Time In Full (OTIF) | Count of eligible orders for which every line's remaining commitment was fully delivered no later than the order's promised date, divided by the number of eligible orders. |
| Eligible Orders | Orders due on or before the snapshot and with positive net commitment. Fully cancelled and not-yet-due orders are excluded. |

Returns do not automatically reopen the order or retroactively invalidate a historical delivery. A returns-adjusted service metric is a separate business definition. Cancellation dates precede or equal the promise date in this dataset; a production model needs effective-dated cancellation history and an agreed rule for cancellations after a missed promise. Over-delivery, replacements, reopenings, mixed units, and promises revised after order creation are not represented. The delivery date is intentionally used in the shipped metric because dispatch-only timestamps cannot establish receipt-based OTIF. All measures are scoped to the snapshot; this is not an arbitrary historical-date analysis.

## 2. Data model

Import the four CSVs from `data/` using their filename stems as table names. Column headers must be preserved.

```text
Orders (OrderID)  1 ─── * OrderLines (OrderID)
OrderLines (LineID) 1 ── * Shipments (LineID)
OrderLines (LineID) 1 ── * Returns (LineID)
```

Use active, one-to-many relationships with **single-direction filtering from the one side**. Do not directly join shipments to returns or sum a flattened many-to-many join: that can multiply quantities. Use order-level dimensions (e.g. scenario, customer, order date) for OTIF reporting. Product/line-level slicers can change the set of evaluated lines and are outside this order-level metric contract.

| Table | Grain | Rows | Key |
|---|---|---:|---|
| Orders | One order and its promise | 200 | OrderID |
| OrderLines | One ordered SKU line | 230 | LineID |
| Shipments | One delivered fulfilment event | 220 | ShipmentID |
| Returns | One return event | 30 | ReturnID |

Set the date columns (columns ending in Date) to **Date** in Power Query. Use null for blank CancellationDate; set quantity columns to **Whole Number** and all IDs/Scenario/SKU to **Text**. Do not create an automatic relationship based on a date. No calendar dimension is required for the fixed snapshot. In a production model, create a dedicated marked date table with explicit role-playing date relationships and a snapshot parameter.

## 3. Reproduce the independent reference test

Python 3.10+; no external dependencies.

```bash
python generate.py
python validate.py
```

- `generate.py`: creates the fictional raw tables and separately hand-specified expected case oracles.
- `tests/expected_by_order.csv`: expected quantities, ratios, eligibility and OTIF for every order.
- `tests/reference.sql`: independent SQLite query, aggregating event tables at line level first and then at the order grain.
- `results/sql_actual_by_order.csv`: observed reference SQL results.
- `results/expected_vs_sql.csv`: detailed expected versus actual evidence with pass/fail status and engine name.
- `results/validation_summary.txt`: test run summary and totals.

The validator checks keys, referential coverage, date and quantity invariants, delivery caps and that cumulative returns do not exceed earlier or same-day deliveries. It then compares all nine metrics on each order (including blank handling). Expected ratios are stored as exact fractions and compared numerically to the reference results. A nonzero exit code indicates a failed assertion or metric comparison.

### Reference results (executed)

| Metric | Total |
|---|---:|
| Original ordered | 11,000 |
| Cancelled | 1,045 |
| Net commitment | 9,955 |
| Gross shipped/delivered | 7,920 |
| Open | 2,035 |
| Returned | 715 |
| Net retained | 7,205 |
| Fill rate | 79.558011% |
| Eligible orders | 170 |
| OTIF orders | 100 |
| OTIF rate | 58.823529% |

All **1,800 SQL reference metric checks** (200 × 9) passed. Separately, the author-provided native Desktop DAX export matched the same fixture in all 1,800 cells. The totals are ratios of aggregate numerators and denominators, not an average of the 200 individual order rates.

## 4. Verify the included Power BI project

Extract the full archive. Open `MJ_Insight.pbip` in a current Power BI Desktop version, retaining its sibling `.Report` and `.SemanticModel` directories. Select **Home > Refresh** to populate the model without external data connections. It includes six pages: Executive overview, Fulfilment analysis, Service level, Cancellations & returns, UAT requested metrics, and UAT supporting checks. The Expected table contains the separately authored fixture rows, and the Failed Checks measure compares all nine actual measure results against those fixtures one order at a time, including intentional blank results. The six pages use native Power BI visuals. The author observed zero failures on the final Desktop report (1,000 primary and 800 supporting checks); the reviewer should independently reproduce this after refresh.

For independent export, execute the saved query `MJ_Insight.SemanticModel/DAXQueries/Order level actual.dax` and compare against the fixtures using the validator below. The following manual-import approach is retained as a fallback or reproducibility exercise. The original DAX query files use query-scoped measures and can also be executed with the four raw tables.

### Manual fallback / independent DAX query

1. Import the CSVs as outlined above; check data types, key uniqueness, and relationship directions.
2. Open DAX Query View and paste the complete `dax/validate_by_order.dax` query. It defines query-scoped measures and returns one row per order, including zeros and blanks.
3. Export or copy the complete 200-row result to a comma-separated UTF-8 CSV with the provided column names (DAX bracketed column headings are accepted). Keep rates as raw decimals rather than formatted percentages. Preserve blank rates. Save it as `dax_actual_by_order.csv`.
4. Run:
   ```bash
   python validate.py --dax-export dax_actual_by_order.csv
   ```
   Inspect the generated `results/expected_vs_dax.csv`; it must show 1,800 PASS outcomes. Investigate any mismatch before submission.
5. Execute `dax/validate_totals.dax` separately and confirm the total values above (including the independently calculated fill/OTIF ratios). Capture actual query output and any corrections in the final test report.
6. For report visuals, create permanent model measures from the expressions in `dax/measures.dax`; query-scoped definitions by themselves do not create permanent model measures. Format rates as percentages and quantities as whole numbers.

The saved order-level Desktop query was executed and exported; other query variants and all additional operational measures are not claimed to have been individually verified natively. See the validation matrix and evidence links.

## 5. Acceptance evidence

The first requested item includes the validated synthetic Power BI project. Before a client production release, agree on metric semantics, repeat UAT in the client environment, and review confidentiality and reproducibility. Use the test CSVs to support user acceptance testing, and provide a clearly labelled actual-versus-expected table generated from the real semantic model.

The SQL checks demonstrate independently computed reference values; they do not substitute for executing the DAX measures.

## Reproduction and metric interpretation
The six-page report is supplied as a PBIX and editable PBIP archive. The source archive includes generator and validator, operational reference, and query files; they are also listed in the item folder for easier review. The global failure card covers nine metrics; the two UAT detail pages deliberately split five primary (1,000) and four supporting (800) checks. Visual colors denote the metric category (delivery/remaining/exception), not SLA achievement; no service target is defined in this synthetic fixture. For a client report use a neutral service-rate card until an approved benchmark exists, then conditional format against that benchmark. Desktop revalidation is required before replacing the preserved PBIX with a visual revision.
