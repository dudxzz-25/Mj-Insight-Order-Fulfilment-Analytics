# 05 — Moving a Power BI report to a new data source

## Executed cutover and rollback addendum

[Lab, source-switch PBIP, original source and mapped exports, evidence and instructions](cutover_lab/README.md). The local CSV binding was switched and restored with 4,708 checks at each of three clean stages; a deliberately corrupted shipment triggered seven failed checks. The mapped target SQL output also matches all 1,800 previously captured native DAX metrics and 200 scenario identities. A separate editable PBIP changes four sources and preserves all 55 measures and 88 report files. Native Power BI refresh was not executed.

![Source migration evidence](cutover_lab/evidence/cutover_evidence.png)

## Technical answer

I treat a source migration as a controlled change to the data contract, not simply a connection-string replacement. I preserve the semantic model's business definitions and compare both sources at identical grain, time cutoff, units, currency and filter context. I do not switch the production report merely because headline cards match.

### 1. Discover, contract and baseline

1. Identify source ownership, report and semantic-model lineage, current storage mode, credentials/gateway, refresh partitions, dataflows, RLS roles, relationships, calculated columns, DAX measures, date roles, report filters, bookmarks, drill-through and downstream consumers.
2. Agree on each KPI's business definition with data owners: order versus invoice date, dispatched versus delivered units, status/cancellation rules, returns, currency, rounding, effective dates and treatment of nulls. Map fields at their actual grain (header, line or event). Record source completeness and whether source history has been corrected.
3. Freeze a consistent cutoff or source snapshot position. Export the legacy results at row/business-key, day, month, store/customer/product and scenario grain where supported. Export the actual Power BI DAX results for the same period and roles; preserve exact numeric precision and blanks. Store version, source query, model commit, refresh time and parameters with the baseline.

### 2. Build a shadow semantic model

Maintain a field mapping with old and new types, keys, null semantics, transformations, cardinality, and known exceptions. Prefer a read-only SQL compatibility view or staging layer to reproduce the existing model contract, avoiding needless downstream changes. Parameterize environment/server/database and separate authentication from code; use approved service credentials, least privilege and the appropriate network gateway. Keep table and column names/data types stable. Preserve model objects and measures where feasible; change a business rule only under an approved change request. Review folding, privacy levels, date calendar, incremental refresh, relationship cardinalities and filters after mapping.

Illustrative Power Query source switch; the legacy and target branches must produce the same contract and be separately tested. The SQL Server example is not a deployed enterprise connection.

```powerquery
let
    Source = Sql.Database(pServer, pDatabase),
    Contract = Source{[Schema = "bi", Item = "order_lines_contract"]}[Data],
    Typed = Table.TransformColumnTypes(Contract, {
        {"LineID", type text}, {"OrderID", type text}, {"SKU", type text},
        {"OrderedQty", Int64.Type}, {"CancelledQty", Int64.Type},
        {"CancellationDate", type date}
    })
in
    Typed
```

For an Oracle migration the actual connector and navigation expression differ; use the connector's native supported navigation and verify folding. Do not blindly reuse the same M expression. If the new source uses changed identifiers, maintain governed crosswalks rather than arbitrary casts; check leading zeros, case sensitivity and key collisions.

### 3. Reconciliation gates

| Level | Check and acceptance |
|---|---|
| Schema | Field names, types, grain and required values compatible |
| Business keys | Exact equality of source/target key sets, no duplicate keys or orphan relationships |
| Record level | Mapped fields equal after only documented normalization |
| Additive metrics | Exact unit counts; approved fixed precision for monetary amounts |
| Ratios | Recalculate from matched numerators and denominators; blanks must match, not coerce to zero |
| Time | Same snapshot, boundaries, timezone, business-date role; test late events and partial periods |
| Disaggregation | Daily/monthly, store/customer/product where valid; detail exceptions, not totals alone |
| Semantic layer | Same DAX query both models, matching filters, RLS roles and blank behavior |
| Report | Visuals, drill-through, bookmarks, filters, cross-highlighting, export and refresh behavior |
| Operations | Refresh reliability, performance, credential rotation and recovery rehearsal |

A discrepancy is either a defect or a documented, owner-approved business change. I separate data defects from measure defects, trace by business key, repair and rerun; I do not use a generous percentage tolerance to hide errors. In the synthetic unit test, non-ratio checks are exact and ratios use absolute tolerance 1e-8 with strict blank handling.

### 4. Executed rehearsal: CSV contract to simulated ERP schema

This is a local, reproducible demonstration, not a live Oracle-to-SQL Server migration. It uses the 200 synthetic orders previously validated in Power BI and Oracle. The legacy CSV tables and new simulated relational source differ in column names, prefixed identifiers, date storage (YYYYMMDD) and null representation of zero cancellations. A compatibility layer maps them back to the existing semantic contract. Both sides execute the same independent reference SQL against their own data path.

| Existing table | New physical table | Grain |
|---|---|---|
| Orders | sales_header | Order |
| OrderLines | sales_item | Item |
| Shipments | delivery | Delivery event |
| Returns | return_event | Return event |

See [target schema](target_schema.sql), [compatibility mapping](compatibility_views.sql) and [audit program](migration_audit.py).

| Executed check family | Count | Failures |
|---|---:|---:|
| Business key controls | 12 | 0 |
| Field comparisons | 2,700 | 0 |
| Order-level metrics and key domain | 1,801 | 0 |
| Scenario/global reconciliation | 189 | 0 |
| Referential coverage | 6 | 0 |
| Total | 4,708 | 0 |

| KPI | Legacy | Mapped target |
|---|---:|---:|
| Ordered units | 11,000 | 11,000 |
| Delivered units | 7,920 | 7,920 |
| Open units | 2,035 | 2,035 |
| Fill rate | 79.558011% | 79.558011% |
| OTIF | 58.823529% | 58.823529% |

Six integration tests passed, including deliberately broken date mapping, missing return, duplicate event introduced by incorrect grain, mismapped customer, and compensating quantity errors that leave the headline shipped total unchanged. The failure-path tests prove the audit detects those defects; they are not actual client incidents.

```bash
cd 05-source-migration
python migration_audit.py
python -m unittest -v test_migration
```

The script emits the full 4,708-row comparison to migration_evidence.csv on execution. [Captured summary](migration_summary.json) and [test run](test_results.txt) are included. The existing [DAX query](../02-oracle-reconciliation/measure_query.dax) can be run separately against old and new Power BI copies and compared using the [prior CSV comparator](../02-oracle-reconciliation/compare_exports.py) after exporting the new results with the identical key/metric contract. The previously captured live DAX and native Oracle results establish the shared fixture baseline, not a new Power BI source-switch execution. Before client cutover I would explicitly run both live models and capture those exports.

### 5. Deployment and rollback

Run legacy and replacement side by side for an agreed cycle (including month-end if material). Review discrepancies with business owners, test actual access roles and measure refresh/interactive performance against baseline. Secure sign-off on a versioned reconciliation report. In a controlled change window, pause scheduled refreshes only with owner approval, deploy the tested semantic model or controlled source parameter change, rebind reports only if required, validate the service/gateway credentials and refresh, then re-run smoke tests against the agreed snapshot. Monitor freshness, query latency and key metrics after deployment. Retain the prior model/source configuration and recoverable checkpoint; on a failed gate, restore the known-good binding/model and schedule, validate, and notify stakeholders. Never assume rollback of a report automatically rolls back upstream data.

References: [Power Query query folding guidance](https://learn.microsoft.com/en-us/power-bi/guidance/power-query-folding), [Power BI relationships](https://learn.microsoft.com/en-us/power-bi/transform-model/desktop-relationships-understand). Anonymized historical examples are documented in [item 02](../02-oracle-reconciliation/PROFESSIONAL_CASES.md).

[Cutover acceptance and rollback decision record](CUTOVER_ACCEPTANCE.md) provides the owners, mandatory gates, no-go triggers and sign-off template for a real migration. It is blank by design; the synthetic rehearsal is not a client approval.
