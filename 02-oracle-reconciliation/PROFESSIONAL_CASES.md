# Two anonymized professional reconciliation cases

These are recovered from the author's prior project discussions and associated technical documentation in November/December 2026. They describe actual BI/Oracle integration work, not cases invented from the synthetic order-fulfilment fixture. Employer names, production ERP table names, IDs, monetary values, dates of transactions and raw records are deliberately omitted. The prior audit notes document the outcomes; neither production query was re-run for this review. The SQL/DAX patterns below are illustrative and use generic schema names. The author should verify these historical summaries before client submission.

## Case 1 — Line-level invoiced amount missing in the source

**Symptom:** During a sales/ABC analysis migration to Oracle ERP records, several alternative invoice-item price/total fields were null in the tested extract. Using them as a source for sales amounts would have yielded missing or understated revenue compared with the existing ERP sales reference.

**Cause:** The chosen columns were not populated for the observed transactions. The populated line movement fields provided quantity and unit price; the appropriate source had to be identified at line grain rather than by repeatedly using header totals.

**Fix:** I used the populated quantity × unit price fields for the line-level amount in the new sales feed, retained validated filters for cancellation/reversal status, and used validated transaction keys when joining movement and invoice-header records. I compared item IDs, order/invoice counts, total quantity and sales value against the reference to detect multiplication or missing records.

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

**Validation:** The technical notes describe the migration as validated on a sample of four orders/invoices and eleven item records. Sales value, quantity and item counts reconciled; the observed joins showed no duplicated transaction items. This establishes a sample-level technical result, not approval of every period or completed business homologation.

## Case 2 — Order total duplicated when aggregated from item-grain rows

**Symptom:** In a sales performance dashboard, the sum of an Oracle extract's order-value column greatly exceeded the corresponding order-header total.

**Cause:** The extract was at order-item grain, but the value was an order-header amount carried into multiple item rows. Summing it produced double/multiple counting. The audit showed the largest repeated amount per order was consistent with the header reference for the sampled orders. A direct SUM or an arbitrary DISTINCT on values is not safe at that grain.

**Fix:** I changed the sales-order fact source to the order-header records (one row per order) rather than summing the repeated header value in the item-level extract. Financial measures used the appropriate order grain; invoice-based billing was reconciled separately. Where item-level sales are needed, use a separate line-grain measure and documented relationship rather than mixing the two amounts.

Illustrative SQL and DAX at the corrected grain:

```sql
SELECT order_id, order_total
FROM erp_order_header;
```

```dax
Ordered Value = SUM(OrderHeaders[OrderTotal])
```

To verify the diagnosis before the switch, group the item extract by order ID, compare counts, minimum and maximum header values, and compare the header amount against the canonical header source. Do not substitute MAX for authoritative header records when repeated amounts conflict.

**Validation:** The historical audit and subsequent report check recorded agreement between dashboard order count and the Oracle header control total after the source correction. The validation was scoped to the audited orders; no production data or actual financial amounts are disclosed here.

## What I would repeat on a new engagement

Confirm the grain, authoritative amount, date and status with the data owner; capture the source snapshot and exact filters; compare per business key; separate transformation issues from DAX and filter-context issues; resolve any exceptions; re-run aggregates and individual cases; record a reproducible audit before rollout. The synthetic FreeSQL and Power BI evidence in this repository demonstrates the same methodology without access to a client's production system.
