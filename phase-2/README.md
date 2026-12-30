# MJ Insight technical review — Phase 2 (items 01–08)

**[Start here: delivery checklist and editable Power BI projects](DELIVERY_CHECKLIST.md)**

This branch adds a separate Phase 2 directory. Phase 1 files and main are preserved. All inputs are synthetic; no client data, employer records or credentials are included.

| Item | Implementation | Executed evidence | Remaining acceptance gate |
|---|---|---|---|
| 01 Reusable QA kit | Config-driven CSV comparator, JSON/HTML client report; order fulfilment and retail profiles | 29 unit tests; 4,176 of 4,176 comparisons pass using separately captured native Phase 1 exports | Fresh engine execution only if specifically required |
| 02 All measures | PBIP report/model inventory; independent reference, export DAX and QA config for all direct measures | 55 measures inspected and reconciled: **28,325/28,325 user-captured native DAX comparisons PASS** across 515 scopes; original 10,143 direct checks overlap; eight inventory/contract tests | Arbitrary visual interactions and external consumers remain outside the tested scopes |
| 03 Delta warehouse | Immutable Delta CDC ledger, SQL MERGE, SCD2 and late/deleted fact views; native 23-scenario parity runner | 10 offline contract tests and 23 original SQLite tests; **23/23 actual Databricks Delta parity tests PASS**, exact fixture verified; dimensional views published and MERGE history inspected | Production hardening outside the synthetic prototype; design uses one Delta ledger and SQL views |
| 04 SQL warehouse benchmark | Native 10M fact CTAS, daily aggregate, six query variants, exact equivalence and telemetry SQL | Local analogue plus native Free Edition synthetic learning run: 10M rows, 960 measure equivalents, five paired repetitions, native query profiles, 36/36 system-history statement matches | Actual interval usage 1.355621 DBU and USD 0.948935 list-price estimate; 15 local isolated-attribution unit tests; [executable cost procedure](benchmark/ISOLATED_COST_ACCEPTANCE.md). Per-variant cost is not measured; authorized assessment workspace required |
| 05 Source refresh | Parameterized PBIP with independently imported source markers, before/after DAX and QA config | **5,200/5,200 native Desktop checks PASS** (200 orders, 1,800 measure values + 800 source markers per source); direct before/after equality | 12 report-page screenshots and four privately retained parameter/preview captures corroborate both runs. Refresh timings and exact Desktop version not captured |
| 06 Regional RLS | Five corrected regional manager roles, deny-all control, audit page and native QA contract | 17,280/17,280 independent local checks; 720/720 January local QA; **720/720 screenshot-derived native checks** across all six roles; deny-all verified | Direct role-aware exports and Service Viewer tests not captured |
| 07 Incremental refresh | Power BI-compatible timestamp view, half-open date parameters, confirmed 36-month/3-month Import policy, operational repair plan | **Native two-period folding confirmed** (529 January, 522 February); 15,485 sales; 864/864 native Databricks and 864/864 Desktop-to-Databricks checks PASS; 13/13 local partition lifecycle tests | Actual Service partition execution not tested; requires authorized Service environment |
| 08 Detailed pilot | Blank metric contract, UAT acceptance and handover templates; five-day base and three priced options | All five commercial arithmetic scenarios checked; fully documented, proposal only | Client approval and scope/access agreement before any booking |

## 01 — Reusable audit kit

From the repository root (Python 3.10+ standard library):

    python -m unittest discover -s phase-2/qa -v
    python phase-2/qa/qa.py phase-2/qa/examples.json --out phase-2/qa/evidence

One JSON config specifies independent expected/actual files, composite keys, per-metric field mapping, exact text or numeric comparison, absolute and relative tolerance, and blank handling. Supports Power BI bracketed headers, Oracle uppercase headers, decimal and fractional fixture values. Rejects duplicate, missing, unexpected or blank keys, malformed or empty CSVs, missing fields and non-finite numeric values. Null is not zero. Comparison failures return a non-zero exit status. Source files are hashed in the summary. No credentials accepted; first export model results independently, then compare. Input dialect and localized number formatting are opt-in per case and overridable per measure; no locale is guessed. For a Brazilian semicolon CSV with decimal comma, configure `"actual_csv": {"delimiter": ";"}` and `"actual_number_format": {"decimal_separator": ",", "thousands_separator": "."}`; for tab-separated exports use `"delimiter": "\t"`. A measure can explicitly set `"actual_number_format": {"percent_as_fraction": true}` (requires a visible percent sign; preserves canonical ratio semantics). The default remains comma-separated UTF-8 and canonical decimals. The 29 real unit tests include Brazilian and tab-separated input, grouping validation, percent handling and invalid format rejection. Re-running the seven captured evidence sets with QA 2.1.0 produced identical summary data (22,687 PASS, 0 FAIL); see the quality revision. Outputs detailed CSVs, HTML summary, JSON counts/hashes. See [captured summary](qa/evidence/summary.json) and [HTML client report](qa/evidence/report.html).

## 02 — Report measure coverage

    python phase-2/measure-audit/build_audit.py
    python -m unittest discover -s phase-2/measure-audit -v

The script reads the existing PBIP archive's model.bim and structured report JSON, finds measure property references on each of six pages, traverses unqualified DAX dependencies and maps them to the semantic model. [Inventory](measure-audit/measure_inventory.csv) separates directly rendered measures from an indirect calculation and five unreferenced measures. External reports, ad hoc queries, or dynamically generated consumers cannot be proven absent by this report-only scan; do not delete measures automatically.

- Directly used: 49.
- Indirect: OnTimeShippedQuantity.
- Unreferenced in report dependency closure: Checks, Open Quantity Rate, Pass Rate, Passed Checks, Validation Status.

[Independent expected CSV](measure-audit/expected.csv) has 200 individual orders, six scenario families and one total. Uses original SQL facts and labelled expectations, separately computes ratios, statuses, expected measures and UAT counts. The extended aggregate totals agree with the first-phase operational reference. The 9 phase-one native measure exports are covered by item 01. The original direct coverage is **executed and passed** (10,143/10,143). The [expanded native export](measure-audit/extended_native_status.json) independently reconciles **all 55 measures across 515 unique scopes: 28,325/28,325 PASS**, including all six non-direct measures and scenario/customer and family/customer intersections. See [native acceptance evidence](measure-audit/NATIVE_ACCEPTANCE_2026-12-28.md). These suites overlap; do not sum them.

In Power BI Desktop open the unchanged PBIX and DAX Query View, execute [all_report_measures.dax](measure-audit/all_report_measures.dax), and export the unrounded result to phase-2/measure-audit/native_actual.csv. Use exactly the exported alias headers, with Scope and Key. Do not use expected.csv as actual. Run:

    python phase-2/qa/qa.py phase-2/measure-audit/native_config.json --out phase-2/measure-audit/native_evidence

The supplied native clipboard export is archived, with a reproducible conversion script and original source hash. The executed reconciliation verified all 10,143 direct cells and then all 28,325 expanded cells, without missing or extra keys. The second export is archived separately. Re-run via `python phase-2/quality/verify_final_acceptance.py`. Arbitrary report visual interactions and external reports are not covered.

## 03 — Delta warehouse

**30 December final written review:** [Product category history (SCD2)](delta/PRODUCT_HISTORY.md) now resolves the category at the sale date. The original 23/23 native results below refer to the pre-change loader; the new revision has executed local SQL/loader tests and a separate native suite awaiting authorized execution. See [operations](delta/OPERATIONS.md) for the sequence-gap and concurrent-writer answers.

[Delta incremental loader and view definitions](delta/delta_loader.py) use PySpark SQL. Input contract is the original full-image CDC sequence: immutable, contiguous sequence positions, explicit UPSERT/DELETE, date-effective customer assertions, integer cent/basis-point amounts. Preflight validates incoming types, conflicting replays, gaps, prior customer/product history and delete-before-create. Successful batches write the immutable event ledger through a single atomic Delta MERGE with batch start ID. Replays insert nothing. Logical SCD Type 2 dimensions collapse unchanged consecutive states without discarding original assertions; retroactive assertions restore or split effective intervals. Facts resolve customer version as of sale date; tombstones retain last full image and are excluded from active sales. Views also expose current customer, continuous calendar, product/channel, event and batch history.

Design choice: one authoritative Delta ledger plus dimensional SQL views, rather than several independently committed Delta tables. This avoids publishing inconsistent dimensions/facts across a partial multi-table write. It recomputes views on read; for a large production warehouse, materialize dimensional Delta tables under a versioned snapshot/release barrier and optimize affected-key processing. A single writer is required; no distributed locking, CDC connector, identity grants, production deployment or performance claim. Natural deterministic keys replace local surrogate IDs; canonical comparison tests business equivalence rather than numeric key identity.

Offline:

    python -m unittest discover -s phase-2/delta -v
    # Original 23 tests (set MJ_DEMO_RAW to original synthetic raw CSV directory):
    cd 04-ecommerce-datawarehouse/production_reference
    python -m unittest -v test_incremental

Captured logs [contract](delta/contract_tests.txt) and [reference](delta/reference_tests.txt) show actual local execution (not Spark/Delta). All 23 original reference scenarios were prepared for the [native parity runner](delta/native_parity.py). In an authorized nonproduction Spark workspace, clone this branch, import native_parity from phase-2/delta (add both local repository paths to sys.path if needed), and call native_parity.run(spark, "approved_catalog.approved_schema", raw_dir="/path/to/original/synthetic/raw"). It creates isolated synthetic ledgers; compares canonical fact/customer/product/event/batch/date/assertion rows after each scenario batch against the original SQLite implementation, and tests rejected batches and pre-commit injected failure. Without original raw fixture it explicitly skips the 23rd scenario. Use the exact same original raw fixture, not substitutions. **Native run completed:** [Databricks Delta parity evidence](delta/NATIVE_PARITY_2026-12-23.md) records 23 PASS, 0 FAIL, 0 SKIP with byte-identical original fixture, successful dimensional view publication, the 1,940-event MERGE and exact snapshot replay without a new commit. [Exact-fixture notebook entry](delta/native_notebook_entry.py) makes fixture hashing and progress reporting reproducible. The original SQLite tests also test database-specific key and transactional behavior; parity runner checks equivalent business output, not SQLite storage internals.

## 04 — Native Databricks benchmark

Read the [runbook](benchmark/RUNBOOK.md). The initial [local results](benchmark/local_10m_results.json) are retained as separately labelled local evidence. On 2026-12-23, an independently executed [native synthetic learning run](benchmark/NATIVE_LEARNING_RUN_2026-12-23.md) processed 10,000,000 Delta rows in the free personal workspace, confirmed 480 identical grouped results (960 measure values, no differences), and recorded all 36 native workload executions, including five paired measured repetitions per scenario and full-year query profile details. The initially empty system history table populated after a delay; all 36 tagged statements matched, exact I/O decreased by approximately 99.28%, and all 30 measured results were confirmed not result-cached. The billing usage table was empty on Dec 23, then populated on Dec 28. [Native billing evidence](benchmark/native_billing_interval_2026-12-28.csv) and [SQL](benchmark/native_billing_interval.sql) verified 1.355621111111111111 DBU and USD 0.948935 estimated list-price cost for the warehouse billing hour encompassing the benchmark. This is not a per-query cost, an invoice, or a proven monetary saving; both variants share the same hourly record. The assessment permits synthetic data and Free Edition; the free run was strictly personal learning, not a commercial deployment. No paid resource was activated.

## Release note

The package is an incremental technical review checkpoint. Items 01–04 have executed or independently captured evidence (item 02 covers all 55 measures across 515 scopes; item 04 billing is shared-interval-level, not per-variant). Items 05 and 07 passed native Desktop reconciliation, with folding and policy directly confirmed for 07. Item 06 passed corrected local tests and all six independently checked native role screenshots (720/720). Source refresh screenshots are now corroborated in the [capture manifest](source-refresh/native_screenshots/legacy_target_2026-12-28/manifest.json); exact timings/Desktop version and Service-side RLS/partition execution remain unverified. Item 08 is documented as a proposal, not a booking. No email sent, no pilot scheduled, no production system accessed. No credentials committed. No service purchased. Evidence from the first review is identified as previously captured; local simulations remain labelled local.


## 05–08 — Assessment evidence

- [05 Source refresh after parameter switch](source-refresh/README.md) — evidence-ready project builder and native two-run comparator (do not substitute local evidence for actual refresh).
- [06 Regional RLS](rls/README.md) — regional roles, report test page, all-month local validation and native acceptance config.
- [07 Incremental refresh](incremental-refresh/README.md) — real Databricks source, exact native group reconciliation, M/policy, closed-partition tests and folding acceptance instructions.
- [08 Detailed pilot](pilot/README.md) — editable blank templates and proposed scope pricing. No contract accepted.

## Quality revision
See [quality revision and evidence index](quality/README.md) for the additional executable checks, replay evidence, native screenshots, and explicit remaining gates.
