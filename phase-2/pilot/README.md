# 08 — Detailed five-day pilot

**Proposal for discussion, not a booked engagement or accepted quote.** The base [Phase 1 pilot](../../07-paid-pilot/README.md) is maintained: one source, up to five primary measures, one focused Power BI report, evidence, one correction cycle and handover; 30 hours at USD 35/hour effective planning rate, USD 1,050 fixed, five business days at six productive hours/day.

## Blank client templates
- [Metric contract](METRIC_CONTRACT_TEMPLATE.md)
- [Acceptance criteria and UAT record](ACCEPTANCE_CRITERIA_TEMPLATE.md)
- [Handover document](HANDOVER_TEMPLATE.md)

## Proposed scope changes

| Scope option | Extra hours | Extra business days | Additional fixed fee | Total hours | Total days | Proposed total USD |
|---|---:|---:|---:|---:|---:|---:|
| Base: one source, five primary metrics | 0 | 0 | 0 | 30 | 5 | 1,050 |
| Second source, separately mapped/reconciled | 12 | 2 | 420 | 42 | 7 | 1,470 |
| Regional RLS (one entitlement design, up to five regional roles) | 12 | 2 | 420 | 42 | 7 | 1,470 |
| Ten primary measures instead of five | 12 | 2 | 420 | 42 | 7 | 1,470 |
| All three additions | 36 | 6 | 1,260 | 66 | 11 | 2,310 |

Budget assumes the second source is accessible with a known contract at one consistent cutoff, no CDC/connectors/provisioning or complex cross-system identity mapping; RLS has an approved region/store entitlement and only one report/model, with positive/negative role tests and an authorized reviewer; additional five measures are of similar complexity, within the agreed process and data grain. No production deployment, paid licenses, external cloud charges, security redesign, privacy assessment, or client support outside pilot is included. Scope changes require written approval; combining changes is conservatively additive and dependencies may change after discovery. No additional fees for in-scope corrections. Start after access and metric sign-off; waiting on third parties pauses schedule by agreement; written work order governs payment and rights.

## Delivery plan for selected options

| Base business day | Gate |
|---|---|
| 1 | Metric contract and acceptance criteria signed; source/access snapshot locked |
| 2 | Source mapping and fixture; add second-source mapping and reconciliation block here if selected (+2 days) |
| 3 | Measures/model/report; add five-measure development and tests here if selected (+2 days) |
| 4 | Reconciliation and negative-case UAT; add RLS entitlement design, role implementation and leakage tests here if selected (+2 days) |
| 5 | Consolidated in-scope corrections, acceptance record, operations handover |

The named days are work blocks, shifted by the options selected. The final sign-off does not authorize production deployment. Examples of source and RLS proof from this assessment are separate synthetic project evidence, not a signed client deliverable.

All eight combinations of the three options (including any two additions) are now explicitly available in [scope_options.csv](scope_options.csv), generated and arithmetically validated by scope_options.py. Any two additions total 54 hours, 9 business days and USD 1,890, subject to the same proposal assumptions.
