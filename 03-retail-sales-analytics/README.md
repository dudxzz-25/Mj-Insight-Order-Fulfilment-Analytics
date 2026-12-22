# 03 — Retail Sales Analytics: technical review

## Final V3 release — 22 December 2026

**Desktop acceptance completed for the approved V3 snapshot.** The definitive PBIX was supplied by the author after acceptance and is preserved unchanged. The original portfolio revision described in the historical technical review below has not been overwritten.

[Final PBIX](final/Retail_Sales_Analytics_V3.pbix) · [Illustrated technical audit](final/Technical_Audit_Report_Final.pdf) · [Complete package (PBIX, PBIP source, raw synthetic data and audit)](final/Retail_Sales_Analytics_V3_Final_PBIX.zip) · [Release notes](final/README.md)

| Validation | Result |
|---|---:|
| Sales rows after exact duplicates removed | 15,485 |
| Total orders | 8,700 |
| Full-year 2025 vs. 2024 growth | 20.32% |
| Jan–Jun 2025 vs. Jan–Jun 2024 growth | 20.83% |
| Store-month keys | 288 |
| Native DAX amount comparisons passed | 576 / 576 |
| Explicit model relationships | 7 active, many-to-one, single-direction |
| Whole-month target and unsupported-slice tests | Passed |

[Native aggregate results](final/audit/desktop_evidence/desktop_acceptance_results.json) · [Store-month reconciliation](final/audit/desktop_evidence/store_month_comparison.csv) · [Relationship metadata](final/audit/desktop_evidence/desktop_relationship_summary.csv)

### Approved Power BI Desktop screenshots

![Executive Overview](final/audit/screenshots/01-executive-overview.webp)

![Products & Categories](final/audit/screenshots/02-products-categories.webp)

![Customers & Market](final/audit/screenshots/03-customers-market.webp)

![Sales Performance & Targets](final/audit/screenshots/04-sales-performance-targets.webp)

![Native relationship manager](final/audit/screenshots/05-model-relationships.webp)

The report uses synthetic portfolio data. Complete-month target comparisons are blank for partial date ranges and unsupported dimension slices; business sign-off for this policy and deployment are outside the audit.

---

## Historical technical review (original portfolio revision)

The original analysis and proposed safeguards are preserved below as historical context. Its references to pending validation describe the pre-V3 state, not the final V3 acceptance above.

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

## 5. Release-quality validation matrix and proposed improvements

The independent reference materializes the 288 store-month keys in [store_month_reference.csv](store_month_reference.csv), using decimal arithmetic and aggregating sales separately before matching monthly targets. Reconciliation gates require complete target coverage, no orphan sales store-month combinations, and equality of aggregate and detail revenue/counts. This is a reference comparison, not an export from the Power BI model.

| Test | Expected outcome | Evidence |
|---|---|---|
| Duplicate VendaID with identical record | Single item retained, no revenue duplication | CSV audit passed |
| Conflicting duplicate VendaID | Audit fails rather than silently selecting a record | Explicit conflict guard |
| Monthly target key completeness | 288 unique store-month combinations | CSV audit passed |
| Sales outside target store-month domain | Zero unmatched keys | CSV audit passed |
| Full-year growth | 20.321630467% | CSV arithmetic passed |
| Matched first-half growth | 20.82666977% | CSV arithmetic passed |
| Full-month target | Exactly one target per store and month contributing to total | Native DAX verification pending |
| Partial-month selection | Proposed comparable target is blank | Proposed measure, native test pending |
| Product/customer/channel selection | Proposed comparable target is blank | Proposed measure, native test pending |
| No previous-year revenue | YoY blank rather than infinity or fabricated 0% | DAX behavior to confirm |
| Refresh cutoff at 30 June 2025 | Comparable YTD 20.83% | Independently calculated; native DAX pending |

The [query-scoped proposed measures](proposed_measures.dax) demonstrate safeguards without overwriting the published model. The YTD measure intentionally removes calendar filters to reconstruct 1 January through the lesser of selected period end and as-of date, preserves non-date dimension filters, and rejects multi-year or future-year selections. It is a YTD metric rather than a generic selected-period metric. The cutoff literal is a reproducible demonstration; production should use a governed data-completeness control, not TODAY() or the last sale in an arbitrarily filtered store. For leap dates the proposed EDATE policy uses the last valid day of the prior month; reconcile that policy with finance before promoting it.

The checked-in calendar query uses the minimum and maximum sales dates as its boundaries; a production calendar should instead span complete reporting years and the complete target horizon, even when sales have not arrived yet. I would explicitly configure every shared relationship as active many-to-one from fact foreign key to unique dimension key, with single-direction filtering from dimension to fact; confirm the calendar is unique, continuous, date-typed, and marked as a date table. I would also hide raw fact columns from ordinary report slicing, use a dedicated certified store-month target page, and prevent comparison under unsupported dimension slices. If a daily allocation is commissioned, its denominator must be the chosen full month (calendar days or approved trading-day weights), and all allocated daily targets must sum back exactly to the approved monthly target.

**Acceptance:** publish the enhanced semantic model only after the Desktop query returns the supplied reference totals, exported store-month results reconcile at every key, relationship/cardinality behavior is confirmed, and the proposed partial-month and unsupported-slice tests pass. Source portfolio files remain unchanged.

Additional references: [Power BI relationships](https://learn.microsoft.com/en-us/power-bi/transform-model/desktop-relationships-understand), [Date tables](https://learn.microsoft.com/en-us/power-bi/guidance/model-date-tables).

## QA release pack
[Proposed explicit relationship definition](proposed_relationships.tmdl), [Desktop acceptance instructions](DESKTOP_ACCEPTANCE.md), and [store/month export comparator](compare_store_month.py) are supplied for a separate copy of the model. Six local reference and negative-case tests passed ([log](test_results.txt)). The 288 keys support 576 amount checks once the actual Desktop export is supplied. The original portfolio repository was not changed and native Retail validation remains pending.
