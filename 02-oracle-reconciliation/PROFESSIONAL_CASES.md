# Two anonymized professional reconciliation cases

These are recovered from the author's prior project discussions and associated technical documentation in November/December 2026. They describe actual BI/Oracle integration work, not cases invented from the synthetic order-fulfilment fixture. Employer names, production ERP table names, IDs, monetary values, dates of transactions and raw records are deliberately omitted. The prior audit notes document the outcomes; neither production query was re-run for this review. The SQL/DAX patterns below are illustrative and use generic schema names. Historical evidence review (22 December 2026): both discrepancies are corroborated by contemporaneous audit notes and saved technical documentation. This is a retrospective evidence review, not a new production query or a claim of formal business acceptance.

## Case 1 — Line-level invoiced amount missing in the source

**Symptom:** During a sales/ABC analysis migration to Oracle ERP records, several alternative invoice-item price/total fields were null in the tested extract. Using them as a source for sales amounts would have yielded missing or understated revenue compared with the existing ERP sales reference.

**Cause:** The chosen columns were not populated for the observed transactions. The populated line movement fields provided quantity and unit price; the appropriate source had to be identified at line grain rather than by repeatedly using header totals.

**Fix:** I used the populated quantity × unit price fields for the line-level amount in the new sales feed, retained cancellation/reversal filters, and used validated transaction keys when joining movement and invoice-header records. There were no registered discounts in the final sample, so other discount/rounding cases remained a separate release check. I compared item IDs, order/invoice counts, total quantity and sales value against the reference to detect multiplication or missing records.

Illustrative SQL pattern (actual business rules and field semantics must be confirmed first):

```sql
SELECT movement.order_id, movement.item_id,
       movement.quantity * movement.unit_price AS sales_amount
FROM erp_sales_movements movement
WHERE movement.is_cancelled = 0
  AND movement.is_reversal = 0;
```

```dax
Sales Amount = SUM(SalesLines[SalesAmount])
```

**Validation:** The saved technical documentation and contemporary reconciliation notes confirm four orders/invoices, eleven distinct item records and ten distinct SKUs. The line-level amount and quantity reconciled to the independent reference, with zero monetary difference across the four sampled orders and no duplicate transaction items in the observed joins. This establishes a sample-level technical result, not approval of every period or completed business homologation.

## Case 2 — Order total duplicated when aggregated from item-grain rows

**Symptom:** In a sales performance dashboard, the sum of an Oracle extract's order-value column greatly exceeded the corresponding order-header total.

**Cause:** The extract was at order-item grain, but the value was an order-header amount carried into multiple item rows. Summing it produced double/multiple counting. The audit compared the naive sum of repeated header amounts with a once-per-order calculation and the line-level total. A separate comparison against the order-grain view confirmed agreement of the order-header amount for 22 common orders; the underlying line total was a distinct measure. A direct SUM or an arbitrary DISTINCT on values is not safe at that grain.

**Fix:** For item-level revenue, I corrected the calculation to use line amounts. For order-value reporting, I selected a one-row-per-order source, and the later sales performance model used order-header records with a null/duplicate-key load guard. Invoice-based billing was reconciled separately. Where item-level sales are needed, use a separate line-grain measure and documented relationship rather than mixing the two amounts.

Illustrative SQL and DAX at the corrected grain:

```sql
SELECT order_id, order_total
FROM erp_order_header;
```

```dax
Ordered Value = SUM(OrderHeaders[OrderTotal])
```

To verify the diagnosis before the switch, group the item extract by order ID, compare counts, minimum and maximum header values, and compare the header amount against the canonical header source. Do not substitute MAX for authoritative header records when repeated amounts conflict.

**Validation:** The original commercial audit records the repeated header amounts as a corrected sample issue. A later order-life-cycle audit found matching header values for 22 common orders and identified one additional cancelled order in the order-grain view. Subsequent sales-performance documentation confirms an order-header fact with unique-key guards and reconciliation of the dashboard order count and sales totals against its extract. These are separate audit scopes, not a single before/after production benchmark. No operational financial amounts or identifying records are disclosed here.

## What I would repeat on a new engagement

Confirm the grain, authoritative amount, date and status with the data owner; capture the source snapshot and exact filters; compare per business key; separate transformation issues from DAX and filter-context issues; resolve any exceptions; re-run aggregates and individual cases; record a reproducible audit before rollout. The synthetic FreeSQL and Power BI evidence in this repository demonstrates the same methodology without access to a client's production system.
