# 06 — Retail regional row-level security

## Design
The approved synthetic Retail V3 model has single-direction store dimension relationships to sales and monthly targets. Add five region roles and a deny-all test role, based on each store's Region, not customer domicile. The existing four report pages, 19 measures and seven relationships are unchanged. Roles restrict `dStores`; filters propagate to both facts. The shared date, customer, product and channel catalogs remain unfiltered by design, and the synthetic customer names are fictitious. This proves store-level transaction and target confidentiality, not authorization to expose real customer personally identifiable data. In a client model, require a separate governed customer-dimension/OLS decision and test direct dimension/export access; do not distribute the editable PBIX to viewers as an RLS control.

| Role | Store IDs |
|---|---|
| Manager_Southeast | 1–4 |
| Manager_South | 5–6 |
| Manager_CentralWest | 7–8 |
| Manager_Northeast | 9–11 |
| Manager_North | 12 |
| Deny_All | No stores |

[Role TMDL](model_patch/roles) contains static, auditable allow rules. Assign approved Entra groups to the correct roles only in a client-authorized Service model. RLS is additive across roles; do not combine deny-all with another role to negate permission. Use Viewer access for managers, not workspace Contributor/Member/Admin. No real identities are assigned by this demo.

The original [Revenue Target] and [Profit Target] measures compare full calendar months at store-month grain. A regional manager sees only eligible stores' full-month targets. Partial periods or product/customer/channel/fact slices yield blank, not allocated target or zero. Targets are never joined to daily sales. A disconnected, intentionally public list of 12 probe IDs drives an audit report page; its measures apply explicit store filters (including REMOVEFILTERS attempts) and return zero counts/blank values for disallowed transactions and targets. The all-store measures attempt to clear report store filters but must still be restricted by RLS. Audit lookups are January 2025 only in the native visual. The full local rehearsal covers 24 months.

## Executed independent local validation
[Local results](local_results.json): 6 roles × 24 months × 12 probes × 10 measures = **17,280/17,280 PASS** (including positive/negative access and blank target rule). The corrected local SQL evaluator parses delivered role predicates and reads the actual model's Power Query region translation, then applies entitlements against the synthetic sales and targets. Expected entitlements use the explicitly specified StoreID sets independently of the displayed region labels. It is not the Power BI security engine. A separate configurable QA kit run of the January slice passes 720/720. Three negative controls deliberately leak revenue, omit a probe or replace a required blank with zero; all are detected.

    python phase-2/rls/run_rls_reference.py /path/to/Retail/data/raw --model "/path/to/Retail Sales Analytics.SemanticModel"
    python phase-2/qa/qa.py phase-2/rls/local_config.json --out phase-2/rls/local_evidence

## Native Desktop acceptance
Extract the original [editable Retail V3 project](../../03-retail-sales-analytics/final/Retail_Sales_Analytics_V3_Final_PBIX.zip) and identify the folder containing the PBIP and both report/model folders.

    python phase-2/rls/build_rls.py "/path/to/Retail Sales Analytics V3" Retail_RLS_QA

Open the new project in Desktop, refresh, verify all six roles in Manage roles, then open the new **RLS QA — January 2025** page. In Modeling > View as, select exactly one role; capture screenshot with role banner and the 12 probe rows. Export the audit table or copy the [DAX query](RLS_January_2025.dax) result only if the actual role context is confirmed. DAX Query View may not honor View As in some Desktop builds; use the role-filtered audit visual or an authorized role-aware query client in that case. Do not simulate roles with a normal slicer. The deny-all role must retain 12 public probes, zero allowed/sales/target counts and blank revenue/target output, even with REMOVEFILTERS. Verify on the normal report pages as well, including slicers and totals. If the generated visual does not render in the installed Desktop version, manually add a Table visual with RLSAudit[ProbeStore] (Don't summarize) and its ten audit measures; this is the same query contract. Keep raw precision or four-decimal currency values; preserve blanks. Native files are named after each role with `_actual.tsv` suffix, and the [native config](native_config.json) validates all 720 cells. CSV exports can be converted to TSV without altering values; if formatted differently use explicit locale options, not guessed decimal conversions.

    python phase-2/qa/qa.py phase-2/rls/native_config.json --out phase-2/rls/native_evidence

**Current status:** on 28 December 2026, the initial native View As test for Manager_Southeast exposed a deny-all defect: the model transforms Portuguese region labels into English, whereas initial RLS rules tested Portuguese labels. Corrected all five roles to match the actual model (Southeast, South, Central-West, Northeast, North), and updated the independent evaluator to read the model translation instead of raw labels. All 17,280 local checks and 720 January comparisons pass after correction. Corrected Desktop View As was directly evidenced by six user-supplied screenshots, one per role, with the active role banner and all twelve probe rows visible. [Screenshot reconciliation](screenshot_evidence/summary.json) compares the manually transcribed visible four-decimal values: **720/720 PASS**, 120 checks per role. Every authorized store returns its expected counts, revenues and full-month targets, every unauthorized store returns zero counts and blank values, partial and product targets remain blank, and REMOVEFILTERS aggregate probes remain scoped to each role. Deny_All returns no transactions or targets. This is screenshot-derived evidence rather than direct exports; the ordinary report pages were not all independently captured under every role. Service Viewer proof remains pending. Do not interpret these local tests as an authorization decision for actual users.

References: [Microsoft RLS guidance](https://learn.microsoft.com/en-us/power-bi/guidance/rls-guidance) and [role management](https://learn.microsoft.com/en-us/power-bi/enterprise/service-admin-rls).

## Quality revision
[Six original Desktop role screenshots](native_screenshots/manifest.json) are now included unedited and hash-verified. [Role-union tests](test_role_union.py) parse the actual role files inside the delivered ZIP and compare all 63 possible nonempty role combinations over 24 months against the independent reference: [93,807/93,807 PASS](role_union_results.json). This local rehearsal specifically proves the expected allow-list union semantics, including Deny_All + an allowed region; it is not a real Service identity test. Never assign Deny_All expecting it to override another role.
