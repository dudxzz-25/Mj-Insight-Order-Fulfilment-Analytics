# Retail semantic-model release gate

The pinned source relationship file has dimension endpoints listed as fromColumn without explicit cardinality. The intended design uses many-side facts and one-side dimensions. The accompanying proposed_relationships.tmdl expresses that design explicitly. Do not assume the original PBIX has the same persisted metadata as its PBIP. Do not overwrite the portfolio or publish a replacement before validation.

1. Open a copy of the original Retail PBIX in Power BI Desktop; inspect Model view. Confirm unique dimension keys, one-to-many relationships, active status and one-direction filters from dimensions to facts. If working on a separate PBIP copy, apply the proposed relationship definitions only after verifying table/column names and source constraints.
2. Update local raw source paths if prompted; refresh. Ensure full calendar years and complete target horizon, with a unique continuous date column marked as the date table.
3. Run validate_retail.dax in DAX Query View, export four result sets. Baseline: 15,485 sales rows/IDs, 8,700 orders, 288 targets, R$23,222,565.943 total revenue; 2025 R$12,682,263.616 vs 2024 R$10,540,302.327; 20.321630467% growth. Jan–Jun 2025 R$5,334,149.512 vs prior R$4,414,712.0185; 20.82666977% growth.
4. Export the store/month result; compare every key and exact revenue/target using compare_store_month.py. Export raw values, decimal point, no thousands separators; preserve blanks. Numeric tolerance is BRL 0.0001 (full calculated revenue precision), not whole currency cents. Confirm displayed rounding separately.
5. Run proposed_measures.dax. Complete January should return the exact target from the reference files; partial January should return blank; full year 2025 with June cutoff yields the H1 comparable rate. Check product/customer/channel filters produce blank targets; individual store selections preserve store target. Check no baseline period gives blank, and multiple years do not produce a misleading YTD ratio.
6. Capture Power BI version, actual files, relationship screenshot, and date. Confirm totals and filtering on the actual report; do not treat local Python results as live engine evidence.

No native Retail DAX was executed by this review. The expected values and reference data are independently reproduced.
