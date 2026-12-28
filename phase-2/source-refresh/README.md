# 05 — Power BI refresh after source switch

## Implementation
The Phase 1 [local source cutover](../../05-source-migration/cutover_lab/README.md) already contains two synthetic compatibility snapshots, isolated rollback and an editable PBIP with parameter `pSourceFolder`. Local checks: 4,708/4,708 before, after and rollback, 1,800/1,800 mapped SQL versus earlier native DAX, and injected-defect rejection. This is not a new Desktop refresh.

[build_source_switch.py](build_source_switch.py) derives a new PBIP archive from the unchanged Phase 1 source-switch ZIP. It preserves all 55 measures, four relationships and report definitions. Each of the four imported tables reads a source-specific marker file, and an additional hidden column records the marker on every imported row. This distinguishes a completed data refresh from merely changing the parameter or reopening identical cached totals. The source data remain identical by construction. This is a synthetic CSV migration between distinct source directories; it does not claim a live ERP migration.

From repository root:

    python phase-2/source-refresh/build_source_switch.py 05-source-migration/cutover_lab/MJ_Insight_Source_Switch_PBIP.zip Source_Switch_Verification.zip

## Native evidence gate
1. Extract separately, open **MJ_Insight.pbip**. In Desktop, Transform data > Edit parameters, set pSourceFolder to the absolute extracted sources/legacy directory; apply and perform a full **Refresh**. Capture parameter and completed refresh screenshots.
2. In DAX Query View run [Source_Refresh_Audit.dax](Source_Refresh_Audit.dax) (also in the project's saved DAX queries). Copy all 200 rows, unrounded data, including the four source columns, as tab-separated text. Save as `legacy_actual.tsv`.
3. Change only pSourceFolder to the extracted sources/target directory, apply and full-refresh. Capture screenshots of the new parameter and successful refresh. Run the same query, save as `target_actual.tsv`. All four markers must now be target. Do not change or copy the expected file to create actual results.
4. Put both actual TSV exports in this folder and run:

    python phase-2/qa/qa.py phase-2/source-refresh/native_config.json --out phase-2/source-refresh/native_evidence

The two independent expected CSVs specify identical 200 business keys and nine measure results: 1,800 comparisons per run plus 800 source-label comparisons per run. Both runs must pass; a stale marker blocks sign-off. Capture exact Power BI version, refresh time, before/after screenshots. Optional rollback to legacy repeats the first gate. Screenshots should avoid publishing personal path names and account identifiers; retain original screenshots privately if they contain sensitive information.

**Current status:** PASS — user-supplied native Power BI Desktop DAX exports for legacy and target were reconciled independently on 28 December 2026: 2,600/2,600 checks per source, 5,200/5,200 total. A direct before/after comparison also confirms identical business keys and all 1,800 measure values, with all four source markers changing from legacy to target. See [native evidence summary](native_evidence/summary.json) and the original [legacy](legacy_actual.tsv) and [target](target_actual.tsv) exports. The user also supplied a screenshot of the loaded report showing zero UAT failed checks. Additional 12 original report-page screenshots and four private parameter/Orders-preview captures were supplied on 28 December. Both source runs show the same operational totals, 1,000/1,000 primary and 800/800 supporting UAT checks, zero failures. [Manifest](native_screenshots/legacy_target_2026-12-28/manifest.json) records screenshot hashes and observed source-specific markers. The private originals containing paths were not distributed. Source attribution is based on user-supplied sequence plus the previously independently compared source-marked exports, not report-page labels. Exact Desktop version and refresh timings were not captured. No production ERP or service deployment is claimed.

## Quality revision
[Loaded dashboard screenshot](native_screenshots/refreshed_overview.webp) is the unedited user capture; it shows zero failed UAT checks, not a source parameter or two completed refresh timings. [Direct comparison](cutover_direct_results.json) independently reruns both fixture comparisons and legacy-to-target equality (1,800/1,800 business measures); 7,000 total comparisons including the two original 2,600-check runs. To add optional rollback, independently refresh legacy, capture the parameter and completed refresh, and export rollback_actual.tsv. Run `python phase-2/source-refresh/cutover_reconcile.py --rollback phase-2/source-refresh/rollback_actual.tsv`. Do not reuse the legacy export as rollback evidence.
