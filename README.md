# MJ Insight | Order Fulfilment Analytics

Power BI analytics and business-rule validation for order fulfilment, using synthetic regression data as of 20 December 2026.

## Dashboard

Six interactive report pages: Executive overview; Fulfilment analysis; Service level; Cancellations & returns; UAT requested metrics; UAT supporting checks.

## Validation results

| Metric | Result |
|---|---:|
| Test orders | 200 |
| Designed scenarios | 20 |
| Primary checks passed | 1,000 / 1,000 |
| Supporting checks passed | 800 / 800 |
| Total failed checks | 0 |
| Pass rate | 100% |

Results observed in Power BI Desktop. Actual DAX results are compared against expected test fixtures. The five primary metrics are ordered quantity, shipped quantity, open quantity, fill rate and OTIF. Supporting checks cover cancellations, returns, eligibility and OTIF flags.

## Operational snapshot

| KPI | Value |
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

Fill rate uses net commitment as denominator. OTIF is order-level: 100 of 170 eligible orders met the requirement. Fully cancelled and not-yet-due orders are excluded from OTIF. Returns reduce retained units without retroactively reopening fulfilled orders. Undefined ratios remain blank.

## Technology

Power BI Desktop, DAX, relational order data (Orders, OrderLines, Shipments and Returns), synthetic regression testing.

## Project status

Power BI dashboard and synthetic UAT results verified visually. Report files and screenshots are pending repository upload. Oracle SQL reconciliation is a subsequent phase and is not claimed as complete.

## Data disclaimer

All displayed operational figures are synthetic test data, not actual company performance. This repository is currently private.
