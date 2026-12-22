# 07 — Fixed-price paid pilot proposal

**Prepared for:** MJ Insight  
**Prepared by:** Eduardo de Toledo Dias  
**Engagement:** Remote Power BI delivery and ERP reconciliation support  
**Commercial proposal:** USD 1,050 fixed fee, estimated 30 hours over five business days (6 hours/day)  
**Status:** Proposal for discussion; no work order, booking or payment has been agreed. This is not a production deployment quote.

## Objective and boundaries

I propose a small, paid pilot covering one bounded business process, such as order fulfilment, to demonstrate how I can support a client-facing Power BI rollout before UAT. I will deliver a tested semantic model/report and reconciliation evidence that a reviewer can reproduce. I can work with an approved synthetic fixture or one client-approved, appropriately sanitized source extract; synthetic data is sufficient for a proof of the methodology. Real client data remains within authorized environments.

### Scope included

- Kickoff and metric contract: one business process, up to five requested primary KPIs (ordered, shipped, open, fill rate and OTIF for the fulfilment example), plus supporting checks needed to explain results.
- One agreed source/extract at a fixed snapshot, one Power BI model/report, typically two to three focused pages for a new pilot (the six-page portfolio example is a separate demonstration), and one structured test dataset of approximately 200 orders or comparable cases, including edge cases.
- Documented model grain, relationships, filters, metric definitions and assumptions; DAX measures and independent SQL reference/reconciliation queries.
- Repeatable UAT and reconciliation, row-level mismatch details and summary control totals, expected/actual test comparison with blank and rounding rules, issue log and release recommendations.
- One remote handover session (up to 45 minutes) and one consolidated in-scope correction/review cycle.

### Delivery schedule

| Business day | Work | Estimated hours | Deliverable |
|---|---|---:|---|
| 1 | Confirm scope, access/snapshot and business definitions; agree acceptance tests | 6 | Metric contract and test plan |
| 2 | Build fixture/source mapping, source queries and dimensional model | 6 | Test dataset and source/model contract |
| 3 | Develop measures and focused report pages | 6 | Working Power BI report |
| 4 | Run independent reconciliation, exception analysis and negative-case tests | 6 | Evidence exports and test results |
| 5 | Final review, in-scope corrections, documentation and handover | 6 | Versioned delivery package and UAT report |
| Total | | 30 | |

Start date by mutual agreement once the scope, data/access and approvals are available. The five-business-day target assumes a responsive reviewer and no external blockers; access delays or decisions requiring business-owner input pause the schedule by agreement. Work is remote from São Paulo (UTC−3), with meeting windows coordinated in advance.

## Commercial terms

| Item | Proposal |
|---|---|
| Fixed price | **USD 1,050** for the bounded scope above |
| Estimated effort | 30 hours; effective planning rate USD 35/h, within previously quoted USD 30–40/h |
| Billing | One fixed-price milestone, invoicing/payment method and due date agreed in the work order |
| Change control | Out-of-scope requests receive a separate written estimate and approval before work begins |
| External costs | Client licenses, paid cloud compute and third-party fees are not included; no paid resource provisioned without authorization |
| Ownership/confidentiality | Client-specific deliverables and usage terms agreed in the work order; client data is never posted publicly |

The fixed fee is for the agreed pilot deliverables, not an open-ended hourly engagement. No additional charges for the included review cycle. After successful pilot acceptance, ongoing remote support of 30–40 hours per week may be discussed separately, subject to mutual agreement on scope, availability and commercial terms. Production integration, complex CDC, multiple sources or reports, new RLS/security redesign, performance tuning at 300M rows, custom connectors and ongoing operational support are excluded unless separately scoped.

## Deliverables and acceptance

1. Editable PBIX (and PBIP source where appropriate and authorized), with a working model that can be opened/refreshed using the agreed data location.
2. Synthetic or approved test dataset, SQL and DAX files, dictionary/metric contract and reproducibility instructions.
3. Test case evidence with actual vs expected at business-key grain; aggregate control totals; exception list with severity and corrective action.
4. A concise client-facing [sample UAT and reconciliation report](SAMPLE_UAT_REPORT.md) and handover instructions.

For the fulfilment pilot, acceptance requires the five agreed primary metrics to reconcile for the locked fixture with no unexplained differences, all supporting checks to satisfy the agreed definitions, zero duplicate or orphan keys, correct filter/blank behavior, and the evidence bundle to be reproducible. Any agreed limitation (such as no access to a live source) must be clearly identified. Critical defects block the acceptance recommendation. Scope or rules changed by the business after approval require change control. If the specified live environment is unavailable, synthetic proof cannot be represented as live source validation.

## Relevant completed demonstration

The [Order Fulfilment UAT dashboard](../01-order-fulfilment/MODEL_AND_TEST_RULES.md) and [Oracle-to-DAX reconciliation](../02-oracle-reconciliation/README.md) illustrate my approach. The synthetic dataset includes 200 orders and 20 deliberately designed scenarios, with a 1,800-check native Power BI test and 1,800-check independent native Oracle comparison. The prior three pairwise comparisons yielded 5,400 matching checks (not 5,400 unique business scenarios).

This proposal is independent of the existing demonstration; the client pilot begins only after scope and commercial terms are accepted.

[Executive commercial proposal (PDF)](Pilot_Proposal.pdf) is a one-page companion suitable for a private email attachment. The full scope, exclusions and commercial qualifications in this document remain authoritative; the PDF is a summary, not a signed work order.
