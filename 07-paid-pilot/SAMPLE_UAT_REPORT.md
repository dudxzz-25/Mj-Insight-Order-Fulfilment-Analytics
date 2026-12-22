# Sample client deliverable | UAT and reconciliation report

**Order Fulfilment — Power BI validation**  
Prepared by Eduardo de Toledo Dias · Evidence date: 22 December 2026  
Dataset cutoff: 20 December 2026, calendar-date snapshot  
Classification: synthetic portfolio demonstration, not client data

> **Technical result: PASS for the tested synthetic scope.** This is an example of the report a client would receive. No actual client has signed off and this is not a production release authorization.

## Executive summary

| Control | Outcome |
|---|---:|
| Orders in scope | 200 |
| Designed scenarios | 20 |
| Requested primary measures | 5 |
| Supporting checks per order | 4 |
| Native Power BI checks matched | 1,800 / 1,800 |
| Native Oracle checks matched | 1,800 / 1,800 |
| Direct Oracle vs Power BI | 1,800 / 1,800 |
| Unexplained differences in the tested fixture | 0 |

![Executive overview](../01-order-fulfilment/screenshots/01-executive.webp)

The results demonstrate consistency of the defined business rules for the locked fixture across DAX, Oracle and independently authored expectations. The 5,400 pairwise comparison outcomes cover the same 1,800 key/metric cells across three pairings; they are not 5,400 unique tests. These synthetic operational figures do not represent the performance of a real distributor.

## Metric reconciliation

Aggregate ratios are recomputed from their respective numerators and denominators.

| Indicator | Expected | Power BI actual | Oracle actual | Status |
|---|---:|---:|---:|---|
| Ordered qty | 11,000 | 11,000 | 11,000 | PASS |
| Delivered qty | 7,920 | 7,920 | 7,920 | PASS |
| Open qty | 2,035 | 2,035 | 2,035 | PASS |
| Fill rate | 79.56% | 79.56% | 79.56% | PASS |
| OTIF | 58.82% | 58.82% | 58.82% | PASS |
| Cancelled qty | 1,045 | 1,045 | 1,045 | PASS |
| Returned qty | 715 | 715 | 715 | PASS |
| Eligible orders | 170 | 170 | 170 | PASS |
| OTIF orders | 100 | 100 | 100 | PASS |

Full-precision comparisons are performed before display rounding. Quantity balance: 11,000 ordered = 7,920 delivered + 2,035 open + 1,045 cancelled. Net commitment = 9,955. Net retained = 7,205 after 715 returned units. OTIF excludes fully cancelled and not-yet-due orders; a later return does not retroactively invalidate an on-time delivery under the fixture rule.

## Selected test cases

| Case | Expected behavior | Actual DAX / Oracle | Result |
|---|---|---|---|
| ORD-0001 on-time full | 10 delivered, OTIF 100% | 10 / 100% | PASS |
| ORD-0003 full but late | Fill 100%, OTIF 0% | 100% / 0% | PASS |
| ORD-0004 partial overdue | 4 delivered, 6 open, fill 40% | 4 / 6 / 40% | PASS |
| ORD-0006 fully cancelled | Open 0, fill and OTIF blank | 0 / blank / blank | PASS |
| ORD-0008 partial cancel and open | 3 delivered of 8 commitment, fill 37.5% | 3 / 37.5% | PASS |
| ORD-0012 multi-line, one late | Fill 100%, OTIF 0% | 100% / 0% | PASS |
| ORD-0015 full return | 10 returned, historical OTIF unchanged | 10 / 100% | PASS |
| ORD-0016 not yet due | Eligible 0, OTIF blank | 0 / blank | PASS |
| ORD-0018 future delivery | Only 4 delivered by cutoff | 4 / 6 open | PASS |

![Detailed requested metrics validation](../01-order-fulfilment/screenshots/05-uat-requested.webp)

## Exceptions and limitations

| ID | Severity | Description | Disposition |
|---|---|---|---|
| UAT-001 | None | No unexplained mismatches in the executed synthetic comparisons | Closed for fixture |
| LIM-001 | Release gate | Real production ERP access, source history, credentials and refresh not in scope | Pending on future client engagement |
| LIM-002 | Release gate | Business definitions for changed promises, post-promise cancellation, over-delivery, timezone and replacement orders not represented | Confirm and extend cases if required |
| LIM-003 | Release gate | Client security roles, capacity/performance and production deployment not tested | Required before production release |

A blank denominator is not a numeric zero. An operational KPI below 100% is not a failed UAT check if expected and actual agree. The objective of this report is correctness, not an operational performance rating.

## Evidence and reproducibility

- [Dataset and business rules](../01-order-fulfilment/MODEL_AND_TEST_RULES.md), [expected by order](../01-order-fulfilment/tests/expected_by_order.csv).
- [Power BI DAX output](../02-oracle-reconciliation/dax_actual.csv), [DAX query](../02-oracle-reconciliation/measure_query.dax).
- [Native Oracle export](../02-oracle-reconciliation/freesql/oracle_actual.csv), [Oracle execution guide](../02-oracle-reconciliation/freesql/README.md).
- [Pairwise audit](../02-oracle-reconciliation/reconciliation.csv), [comparator](../02-oracle-reconciliation/compare_exports.py).
- [PBIX](../01-order-fulfilment/MJ_Insight.pbix) and [editable source](../01-order-fulfilment/source/MJ_Insight_Order_Fulfilment_Final.zip).

## Sign-off recommendation

The synthetic regression suite meets the specified test acceptance criteria. Recommend acceptance of the demonstration evidence only. Production release requires client-approved data contract, source/semantic model reconciliation, user access and refresh tests, and designated stakeholder approval.

| Role | Status |
|---|---|
| Technical preparer | Evidence assembled |
| Client business owner | Not applicable — demonstration only |
| Client technical reviewer | Not yet reviewed |
| Production release owner | Not authorized |
