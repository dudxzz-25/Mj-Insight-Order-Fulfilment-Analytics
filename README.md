# MJ Insight | BI & Data Engineering Technical Assessment

**Power BI · DAX · Oracle SQL · Python QA · Databricks SQL · Delta Lake**

End-to-end analytics, data engineering and delivery assurance demonstration for MJ Insight's two-stage technical review. All assessment datasets are synthetic. Native platform captures, independently calculated references, offline simulations and outstanding acceptance gates are clearly distinguished.

## Start here — latest submission

| | Review |
|---|---|
| **Phase 2 · Platform implementation and validation** | **[Open the latest assessment](https://github.com/dudxzz-25/Mj-Insight-Order-Fulfilment-Analytics/tree/phase-2-final-acceptance/phase-2)** · [Delivery checklist](https://github.com/dudxzz-25/Mj-Insight-Order-Fulfilment-Analytics/blob/phase-2-final-acceptance/phase-2/DELIVERY_CHECKLIST.md) · [Evidence and limitations](https://github.com/dudxzz-25/Mj-Insight-Order-Fulfilment-Analytics/blob/phase-2-final-acceptance/phase-2/quality/README.md) |
| **Phase 1 · Original technical assessment** | [Original submission snapshot](https://github.com/dudxzz-25/Mj-Insight-Order-Fulfilment-Analytics/tree/46728a6a9f52c82c1ba43d6a13067bd3976a57b2) · detailed original evidence below |

### Phase 2 at a glance

| Evidence | Observed result |
|---|---:|
| DAX measures reconciled | **55/55** |
| Native DAX comparisons | **28,325/28,325 passed** |
| Native Delta regression tests | **23/23 passed** |
| Databricks SQL benchmark | **10 million synthetic fact rows** |
| Native source-switch reconciliation | **5,200/5,200 passed** |

Test counts describe distinct evidence suites; overlapping checks are not added together.

## Phase 2 — reviewer navigation

| Item | Deliverable | Evidence |
|---|---|---|
| 01 | Reusable Python QA framework | [QA kit and configuration](https://github.com/dudxzz-25/Mj-Insight-Order-Fulfilment-Analytics/tree/phase-2-final-acceptance/phase-2/qa) |
| 02 | All-measure DAX reconciliation | [55-measure native acceptance](https://github.com/dudxzz-25/Mj-Insight-Order-Fulfilment-Analytics/blob/phase-2-final-acceptance/phase-2/measure-audit/NATIVE_ACCEPTANCE_2026-12-28.md) |
| 03 | Delta incremental warehouse | [Native 23-scenario parity](https://github.com/dudxzz-25/Mj-Insight-Order-Fulfilment-Analytics/blob/phase-2-final-acceptance/phase-2/delta/NATIVE_PARITY_2026-12-23.md) |
| 04 | Native SQL warehouse benchmark | [Measured profiles and billing evidence](https://github.com/dudxzz-25/Mj-Insight-Order-Fulfilment-Analytics/blob/phase-2-final-acceptance/phase-2/benchmark/NATIVE_LEARNING_RUN_2026-12-23.md) |
| 05 | Power BI source switch | [Migration and refresh evidence](https://github.com/dudxzz-25/Mj-Insight-Order-Fulfilment-Analytics/blob/phase-2-final-acceptance/phase-2/source-refresh/README.md) |
| 06 | Regional row-level security | [RLS and target validation](https://github.com/dudxzz-25/Mj-Insight-Order-Fulfilment-Analytics/blob/phase-2-final-acceptance/phase-2/rls/README.md) |
| 07 | Incremental refresh and query folding | [Policy, folding and historical corrections](https://github.com/dudxzz-25/Mj-Insight-Order-Fulfilment-Analytics/blob/phase-2-final-acceptance/phase-2/incremental-refresh/README.md) |
| 08 | Detailed paid pilot | [Templates, scope options and pricing](https://github.com/dudxzz-25/Mj-Insight-Order-Fulfilment-Analytics/blob/phase-2-final-acceptance/phase-2/pilot/README.md) |

**Editable Power BI projects:** [Source migration](https://github.com/dudxzz-25/Mj-Insight-Order-Fulfilment-Analytics/blob/phase-2-final-acceptance/phase-2/models/05_Source_Switch_PBIP.zip) · [Regional RLS](https://github.com/dudxzz-25/Mj-Insight-Order-Fulfilment-Analytics/blob/phase-2-final-acceptance/phase-2/models/06_RLS_PBIP.zip) · [Incremental refresh](https://github.com/dudxzz-25/Mj-Insight-Order-Fulfilment-Analytics/blob/phase-2-final-acceptance/phase-2/models/07_Incremental_Refresh_PBIP.zip). Extract the relevant project and follow the delivery checklist before opening it in Desktop.

**Acceptance boundaries:** the Databricks experiment measured a shared billing interval, not separate per-variant monetary costs. Power BI Service viewer testing and physical incremental-refresh partition execution require an authorized environment. See the [complete evidence index](https://github.com/dudxzz-25/Mj-Insight-Order-Fulfilment-Analytics/blob/phase-2-final-acceptance/phase-2/DELIVERY_CHECKLIST.md) for precise scope and reproducibility. The pilot is a non-binding proposal, not a booked engagement.

---

# Phase 1 — original technical assessment

The following is the original review narrative, retained as historical documentation. References to pending validations in this section describe the Phase 1 state; the Phase 2 index above records subsequent evidence.

Power BI analytics and business-rule validation for order fulfilment, using synthetic regression data as of 20 December 2026.


**Public assessment link (synthetic dashboard and reproducible evidence only):** [Order Fulfilment | Power BI & UAT](https://github.com/dudxzz-25/order-fulfilment-powerbi-uat). The complete technical review, including the non-binding commercial proposal and anonymized professional cases, is available in this public repository.

## 01 — Power BI report and UAT

[Open the PBIX](01-order-fulfilment/MJ_Insight.pbix) · [Download editable project source](01-order-fulfilment/source/MJ_Insight_Order_Fulfilment_Final.zip) · [Model and business rules](01-order-fulfilment/MODEL_AND_TEST_RULES.md) · [55 model measures](01-order-fulfilment/dax/model_measures.dax)

![Executive overview](01-order-fulfilment/screenshots/01-executive.webp)

Six interactive report pages:

1. [Executive overview](01-order-fulfilment/screenshots/01-executive.webp)
2. [Fulfilment analysis](01-order-fulfilment/screenshots/02-fulfilment.webp)
3. [Service level](01-order-fulfilment/screenshots/03-service.webp)
4. [Cancellations & returns](01-order-fulfilment/screenshots/04-exceptions.webp)
5. [UAT requested metrics](01-order-fulfilment/screenshots/05-uat-requested.webp)
6. [UAT supporting checks](01-order-fulfilment/screenshots/06-uat-supporting.webp)

| Validation | Result |
|---|---:|
| Test orders | 200 |
| Designed scenarios | 20 |
| Primary checks passed | 1,000 / 1,000 |
| Supporting checks passed | 800 / 800 |
| Failed checks | 0 |
| Pass rate | 100% |

Observed in Power BI Desktop screenshots and independently confirmed using the author-provided DAX query result export. Five primary measures: ordered, shipped and open quantities, fill rate and OTIF. Four supporting checks: cancellations, returns, eligibility and OTIF flags.

| Operational snapshot | Value |
|---|---:|
| Ordered units | 11,000 |
| Cancelled units | 1,045 |
| Net commitment | 9,955 |
| Delivered units | 7,920 |
| Open units | 2,035 |
| Returned units | 715 |
| Net retained units | 7,205 |
| Fill rate | 79.56% |
| OTIF | 58.82% |

Fill rate uses net commitment as denominator; 100 of 170 eligible orders met OTIF. Fully cancelled and not-yet-due orders are excluded from OTIF. Returns reduce retained units without retroactively reopening fulfilled orders. Undefined ratios remain blank.

[Source datasets](01-order-fulfilment/data/) · [Independent expected fixture](01-order-fulfilment/tests/expected_by_order.csv) · [SQLite reference SQL](01-order-fulfilment/tests/reference.sql)

## 02 — Oracle ERP-to-DAX reconciliation

**Native Oracle FreeSQL 26ai validation completed on 22 December 2026:** 200 orders, 1,800 checks, zero failures. [Reproducible browser SQL and exported evidence](02-oracle-reconciliation/freesql/README.md).

[DAX query results (CSV)](02-oracle-reconciliation/dax_actual.csv) · [Complete three-way audit](02-oracle-reconciliation/reconciliation.csv)

[Reproduce the reconciliation](02-oracle-reconciliation/README.md) using a dedicated personal Oracle sandbox, the same synthetic data, SQL queries, a live DAX query and a Python CSV comparator.

| Evidence | Status |
|---|---|
| Power BI synthetic UAT | Passed |
| SQLite independent reference | Passed |
| Oracle SQL and DAX queries | Prepared |
| Native Oracle FreeSQL 26ai read-only reconciliation | 1,800 / 1,800 passed |
| Oracle CSV vs independent fixture | 1,800 / 1,800 passed |
| DAX CSV vs independent fixture | 1,800 / 1,800 passed |
| Direct Oracle CSV vs Power BI DAX CSV | 1,800 / 1,800 passed |
| Combined pairwise metric audit | 5,400 / 5,400 passed (zero failures) |
| Scenario identity comparison | 600 / 600 passed, in addition to metric checks |
| Two real professional discrepancy examples | [Anonymized cases corroborated by historical audit records](02-oracle-reconciliation/PROFESSIONAL_CASES.md); retrospective evidence review complete |

## 03 — Retail Sales Analytics technical review

[Technical answers and reproducible audit](03-retail-sales-analytics/README.md). Independently verified 15,513 raw rows, 28 repeated VendaIDs with identical payloads, 15,485 valid rows and 20.32% full-year revenue growth. The January–June comparison is 20.83%. **Final V3 Desktop acceptance completed:** 576/576 store-month amount checks passed, zero failures, and seven explicit active relationships confirmed.

[Final PBIX](03-retail-sales-analytics/final/Retail_Sales_Analytics_V3.pbix) · [Technical audit with screenshots](03-retail-sales-analytics/final/Technical_Audit_Report_Final.pdf) · [Complete editable project and evidence](03-retail-sales-analytics/final/Retail_Sales_Analytics_V3_Final_PBIX.zip) · [Final release](03-retail-sales-analytics/final/README.md)

![Retail Sales Analytics V3 Executive Overview](03-retail-sales-analytics/final/audit/screenshots/01-executive-overview.webp)

## 04 — Ecommerce Data Warehouse: demo to production

[Technical answer and implementation](04-ecommerce-datawarehouse/README.md) · [Executable incremental reference](04-ecommerce-datawarehouse/production_reference/) · [Test results](04-ecommerce-datawarehouse/test_results.txt).

23 local integration tests passed, including the original 1,800-sale synthetic fixture, incremental upserts, immutable replay, transactional rollback, SCD Type 2 geographic history and late-arriving sales. The original demo and reference gross amounts agree; the one-cent net rounding difference is individually reconciled and requires an approved production policy. No live CDC integration or production deployment is claimed.

## 05 — Power BI source migration

[Migration methodology and shadow-source rehearsal](05-source-migration/README.md) · [Reconciliation summary](05-source-migration/migration_summary.json) · [Integration tests](05-source-migration/test_results.txt).

Executed 4,708 source/target checks (zero failures) on the existing synthetic 200-order fixture, plus six integration tests including deliberate defects. The executed [source cutover and rollback lab](05-source-migration/cutover_lab/README.md) adds an atomic local CSV source switch, 4,708 pre-cutover, 4,708 post-cutover and 4,708 rollback checks (all passed), 1,800 comparisons to the previously captured native DAX baseline, and a deliberate error detected before restoring the legacy binding. [Migrated PBIP source variant](05-source-migration/cutover_lab/MJ_Insight_Source_Switch_PBIP.zip) preserves 55 measures and 88 report files. Native Power BI refresh remains a release gate.

![Source cutover results](05-source-migration/cutover_lab/evidence/cutover_evidence.png)

## 06 — Large Databricks model performance

[Diagnostic and optimization plan](06-databricks-performance/README.md) · [SQL diagnostics](06-databricks-performance/diagnostics.sql) · [Benchmark evaluator](06-databricks-performance/benchmark.py).

Covers model/report, DAX, Databricks SQL, refresh, retention and cost. Six evaluator unit tests passed. A [measured local SQL analogue](06-databricks-performance/local_benchmark/README.md) uses 1,000,000 synthetic rows, 20 matched warm trials per workload, and 960 exact equivalence checks (zero failures). The 300-million-row and 25-second scenario was supplied by MJ Insight; no native Databricks, client workspace, DBU savings or end-to-end report performance claim is made.

![Local SQL benchmark](06-databricks-performance/local_benchmark/benchmark_evidence.png)

## 07 — Paid pilot

[Fixed-price pilot proposal](07-paid-pilot/README.md) · [Example client UAT report](07-paid-pilot/SAMPLE_UAT_REPORT.md).

Proposed five business days, 30 estimated hours (6 hours/day), USD 1,050 fixed price for a bounded pilot, subject to mutual agreement.

No employer or real customer data is included. This repository is public. All operational figures are synthetic test scenarios, not actual business performance.

## Final QA and reviewer handoff

[QA execution log](QA_TEST_RESULTS.txt) · [Offline QA runner](run_qa.py). The regression suite now includes 8 comparator tests, 6 Retail reference tests, 23 Data Warehouse tests (including original synthetic snapshot), 6 migration tests and 6 benchmark evaluator tests. The 5,400 metric and 600 scenario comparisons, 4,708 migration comparisons and local tests all passed. The original Power BI report and semantic model remain unchanged; the editable archive has updated explanatory documentation. [Retail Desktop acceptance](03-retail-sales-analytics/final/README.md) is complete for the approved V3 snapshot; the original historical acceptance plan remains archived. The anonymized historical examples have been corroborated against saved documentation and audit notes; no production ERP query was re-run. [Pilot proposal PDF](07-paid-pilot/Pilot_Proposal.pdf) summarizes the proposed USD 1,050 fixed fee. No client submission or production deployment has occurred.

Run `python run_qa.py` from this repository. It uses only Python's standard library; the full original ecommerce fixture test is optional unless MJ_DEMO_RAW points to the original generated raw directory. The published captured run includes that fixture. The GitHub workflow runs the local suite without client connections; check its actual status rather than treating configuration as a passing CI run.
