# 03 — Retail Sales Analytics: technical review

**Source:** [Retail Sales Analytics portfolio](https://github.com/dudxzz-25/retail-sales-analytics-powerbi) at commit `fea95f7f2649e529ee29148080dcc48f5d36193d`. Synthetic dataset only. Independent CSV audit completed; live Power BI verification of this separate model is pending.

The audit uses the exact published raw CSVs. The retrieved Git blob SHA for fVendas.csv is `35f32b55910387cc73d3e1d88d8d3da66c9c145c`; fMetas.csv is `dabb6420a21b938c4ee634b0a1413dce68516e17`. Both retrieved files were verified against these hashes.

## 1. Which rows were removed and by what rule?

The sales fact is at order-item grain, identified by VendaID, not PedidoID. The existing Power Query first types the columns, applies `Table.Distinct(ChangedType, {"VendaID"})`, replaces null Desconto with 0, then retains rows with positive quantities and nonnegative unit prices and costs.

| Audit | Count |
|---|---:|
| Raw sales records | 15,513 |
| Duplicate VendaID groups | 28 |
| Excess duplicate copies | 28 |
| Conflicting payloads for duplicate IDs | 0 |
| Removed by the subsequent quantity/price/cost filter | 0 |
| Final sales rows | 15,485 |
| Null discounts after deduplication | 107 |
| Distinct order IDs | 8,700 |

All repeated VendaIDs were exact duplicate records. The [duplicate audit](duplicate_rows.csv) identifies all 28 keys, both raw CSV row positions (header = line 1), and which equivalent copy the independent audit retained as a reference. It does not claim that Power Query necessarily retained the first physical row; Microsoft documents that Table.Distinct does not guarantee which duplicate survives. Since all payloads match, either copy yields the same dataset. For conflicting duplicate payloads in production I would define a verified source priority or a last-updated rule, and quarantine unresolved keys rather than choose arbitrarily.

## 2. How monthly targets relate to daily sales

The two fact tables have different grains: fVendas is one row per order item and fMetas is one row per store per month. The raw target data confirms 288 unique store-month keys (12 stores × 24 months), with each target dated on the first day of its month.

The documented dimensional design uses dCalendario and dLojas as shared dimensions, with one-to-many single-direction filters to each fact. The target measure is `SUM(fMetas[MetaReceita])`; it must not be joined directly to the daily sales fact or multiplied by the number of daily sales rows. Monthly/yearly calendar and store selections select the shared periods and locations. Product, customer and channel filters apply to sales, not to store-level targets; comparison outside the shared grain must be explicitly labeled or disabled.

**Important limitation:** the existing target date key is the first day of each month. A day-range filter that excludes the first day can omit the monthly target, and one that includes it can show the entire monthly target for a partial period. I would enforce store-month comparison, or define a documented daily allocation if the business needs MTD pacing. Also, the checked-in relationship TMDL lists dimension endpoints as fromColumn and fact endpoints as toColumn without explicit cardinality settings. The documentation states the intended 1:* dimension-to-fact design, but the persisted PBIX cardinality/filter direction must be confirmed in Model view; I did not infer it from the diagram alone or change that portfolio model.

## 3. How 20.32% growth is calculated

The existing semantic model defines:

```dax
Receita Total =
SUMX(fVendas, fVendas[Quantidade] * fVendas[PrecoUnitario] * (1 - fVendas[Desconto]))

Receita Ano Anterior =
CALCULATE([Receita Total], SAMEPERIODLASTYEAR(dCalendario[Date]))

Crescimento YoY % =
DIVIDE([Receita Total] - [Receita Ano Anterior], [Receita Ano Anterior])
```

The independent CSV calculations yield:

| Period | Revenue (BRL) |
|---|---:|
| 2024 full year | 10,540,302.33 |
| 2025 full year | 12,682,263.62 |
| Difference | 2,141,961.29 |
| Growth | 20.32% |

Percentages are computed before rounding display values; the formula returns blank when the prior period denominator is zero/blank. The 20.32% is specifically full-year 2025 versus full-year 2024. The generic measure operates on the current date filter context, so selecting both years is not equivalent to selecting just 2025.

## 4. Behavior in the middle of a year

SAMEPERIODLASTYEAR shifts the selected date context back one year. If a report selects January–June 2025, the corresponding baseline is January–June 2024, not full year 2024. The independent reference gives:

| Matched period | Revenue (BRL) |
|---|---:|
| Jan–Jun 2024 | 4,414,712.02 |
| Jan–Jun 2025 | 5,334,149.51 |
| Growth | 20.83% |

Selecting an entire incomplete year can create a misleading comparison if data is loaded only up to a midyear cutoff while the calendar contains future dates. In a production report I would use an explicit refresh/as-of date, apply the same calendar cutoff to both years, document leap-day/month-end handling and use a labeled comparable YTD measure (not simply compare year-to-date sales to a full prior year).

## Reproduce and verify

1. Retrieve the two raw CSVs from the source portfolio repository at the commit above.
2. Run `python audit_retail.py /path/to/data/raw --out .`. Read [audit_summary.json](audit_summary.json) and [duplicate_rows.csv](duplicate_rows.csv).
3. Open the source Retail Sales Analytics PBIX and verify the relationship cardinalities and active filter directions in Model view. Run [validate_retail.dax](validate_retail.dax) in DAX query view. Compare the returned counts, full-year and first-half revenues and store-month target coverage with the audit.

The independent reference validates the input data and arithmetic. The live DAX results for this specific portfolio model are still pending; source TMDL and documented logic were inspected, not executed on Power BI Desktop.

References: [Table.Distinct](https://learn.microsoft.com/en-us/powerquery-m/table-distinct), [SAMEPERIODLASTYEAR](https://learn.microsoft.com/en-us/dax/sameperiodlastyear-function-dax).
