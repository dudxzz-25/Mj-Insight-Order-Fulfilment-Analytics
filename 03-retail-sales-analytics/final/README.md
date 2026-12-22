# Retail Sales Analytics | V3.0
**Prepared for MJ Insight — reviewed Power BI project**

## Final release — 22 December 2026

**Retail_Sales_Analytics_V3.pbix** is the definitive, author-supplied Power BI Desktop file, preserved byte-for-byte. Open it directly in Power BI Desktop. The separate PBIP project is provided as editable source. The PBIX SHA-256 is `ac9a1fef5af244ae1cd5f9351299c0177313da2cc4763fd9011686206b416ab5`.

## Open and validate editable source
1. Extract the entire ZIP to a local folder. Do not separate the Report and SemanticModel folders.
2. Open **Retail Sales Analytics V3.pbip** in Power BI Desktop (use a version that supports PBIP/PBIR and TMDL; the input was authored with these formats).
3. Select **Refresh** to load the embedded datasets. The revised project intentionally contains no stale Desktop cache. No personal filesystem path or external connection is needed. Wait until all tables finish loading.
4. Open all four report tabs and check visual rendering and slicer interactions.
5. In DAX Query View, run **audit/Desktop_Acceptance.dax**, then **audit/Store_Month_Reconciliation.dax** and **EVALUATE INFO.VIEW.RELATIONSHIPS()**. Compare the export against the independent reference with the included Python comparator.
6. Once verified, optionally use File > Save as to create a PBIX copy. Keep the original project unchanged.

## Release scope
- Original four pages and 57 data visuals retained with 4 new page headings. Layout coordinates were redesigned on a consistent 1920 × 1280 canvas. The original 2025 visual-level filter on the executive YoY card is retained and identified in its label.
- English report pages, chart titles, semantic tables, fields and measures. English display labels for month/day names, channels, regions, categories, customer/store labels and product types; Brazilian place names, brands, codes and IDs are retained as proper names or identifiers.
- Amethyst dark report canvas (#231532), plum panels (#352244), KPI surfaces (#422B57), 2-pixel purple borders (#8F66BC), and light high-contrast text. Dropdown slicers come first, then KPI cards, then a consistent chart grid. Both matrices span the full report width with visible horizontal and vertical grids, alternating row colors, and emphasized headers/totals. Product matrix groups by category before product. Value-ranked bar charts sort descending, while chronological and age-band ordering is retained. Generated subtitles are suppressed to avoid mixed host-language captions.
- Original fact cleanup, measure arithmetic and relationship endpoints preserved; currency is displayed as BRL (R$), not converted to USD. Source parsing remains compatible with the original files.
- Monthly revenue and profit target measures return blank when the selection contains any partial month, or when a direct product, customer, channel or sales-fact filter makes a store-month comparison unsupported. Target attainment and revenue variance inherit this rule; variance is explicitly blank when the target is unavailable. Actual revenue is still visible. This is a whole-month comparison policy, not a daily or MTD target allocation. Confirm business acceptance before production use.
- Product/customer chart titles do not claim a Top 10 because the input definitions contained no corresponding Top N filter.
- All six raw CSVs are included unchanged under data/raw and embedded losslessly in the M queries to make the snapshot portable. Future external refresh requires replacing the embedded snapshot or rebuilding the source connection.

## Provenance and independent audit
The attached PBIP definitions are the source for the report and semantic model. The CSV snapshot was recovered from the audited portfolio commit fea95f7f2649e529ee29148080dcc48f5d36193d. All six Git blob hashes match the retrieved files; embedded payloads decode byte-for-byte to these files. These are synthetic portfolio data, not a live customer feed.

| Check | Reference outcome |
|---|---:|
| Raw sales rows | 15,513 |
| Duplicate copies removed | 28 (identical payloads; no conflicts) |
| Final sales rows | 15,485 |
| Orders | 8,700 |
| Full year 2024 revenue | R$10,540,302.33 |
| Full year 2025 revenue | R$12,682,263.62 |
| Full-year YoY growth | 20.32% |
| Jan–Jun 2025 vs Jan–Jun 2024 | 20.83% |
| Unique store-month keys | 288 |
| Total revenue targets | R$22,564,455.84 |
| Full January 2025 target | R$759,304.33 |
| January 1–15 / January 15–31 | Blank / blank |
| Relationships | 7 dimension-to-fact, active single-direction many-to-one (confirmed in the original model by user-supplied Desktop metadata) |

Prior Desktop audit results were supplied for the original project and query-scoped correction; the current release was checked independently against the raw CSVs and structurally validated for JSON parsing, all 57 original data-visual bindings, layout geometry, relationship endpoints, source integrity and target-policy reference calculations. The V3 semantic model definition is byte-identical to V2. Six independent regression tests passed. The revised V3 was opened and rendered in Power BI Desktop by the author, who approved the four-page design and supplied the actual DAX query results on 22 December 2026. All aggregate and target-policy checks passed; 288 store-month pairs were reconciled against the independent reference (576/576 checks passed at BRL 0.0001 tolerance). The seven explicit relationships are active, many-to-one and single-direction. INFO.VIEW.RELATIONSHIPS also exposed an automatically generated, hidden RegistrationDate hierarchy link; it is not an extra sales/target relationship. Evidence is in audit/desktop_evidence. The final PBIX was supplied by the author after Desktop acceptance and is included unchanged. Its archive integrity was checked; no independent Power BI Desktop execution of the supplied binary was performed here. Client-side business approval of the complete-month target rule and production deployment remain outside this review.

## Final audit
See [Technical_Audit_Report_Final.pdf](Technical_Audit_Report_Final.pdf) and audit/desktop_evidence for the reviewed results, exact exported data, reference comparison and relationship metadata. The five original screenshots are under audit/screenshots.

## Approved dashboard

![Executive Overview](audit/screenshots/01-executive-overview.webp)

![Products & Categories](audit/screenshots/02-products-categories.webp)

![Customers & Market](audit/screenshots/03-customers-market.webp)

![Sales Performance & Targets](audit/screenshots/04-sales-performance-targets.webp)

![Model relationships](audit/screenshots/05-model-relationships.webp)

