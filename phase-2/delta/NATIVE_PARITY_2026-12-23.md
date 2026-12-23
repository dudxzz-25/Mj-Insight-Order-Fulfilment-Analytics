# Native Delta Lake — exact original fixture and 23-scenario parity (2026-12-23)

**Result: 23 PASS, 0 FAIL, 0 SKIP.** The real native Databricks Spark notebook completed successfully in 8.9 minutes at approximately 15:58 GMT-03. This is native Delta execution (not SQLite simulation), on Databricks Free Edition with synthetic personal-learning data only. No paid compute or client data was used. The assessment explicitly allowed synthetic fixtures and Free Edition; this is not a commercial deployment.

## Provenance and exact fixture

The Git folder was checked out to `phase-2-technical-review` at commit `56f2b9692c0b4672176684d6268218b5cfb3ba52` (the original loader and harness were unchanged). The original ecommerce-datawarehouse Git folder was at its pinned commit `e0221d69953b644c49a9501d0c3af6a1165965c8`. Its generator ran in a temporary directory without changing either Git folder. Generator SHA-256 was verified before execution.

| File | SHA-256 | Result |
|---|---|---|
| generate_source.py | 01f2065be779ac5ea0b5d6417617dddb5c0e68ff6ca1f211f91fccb355007780 | MATCH |
| customers.csv | 94f2a79f4d3e7192222d3450cc5272a7841a4fcac641b3e4b15bab6e08dd2230 | MATCH |
| products.csv | 76b039b1e54f1fff62fc10cf7f5bf194bc6983641ccd1a8a792ffb07fbc046aa | MATCH |
| sales.csv | d72b92897395202158d00535a2c3c35a7c9095545ae02d336f662c63f56aa031 | MATCH |

Actual output of the notebook: `FINAL COUNTS {'PASS': 23}`; command status **Cell succeeded**. The native [parity harness](native_parity.py) compared canonical fact, customer history, product, event ledger, batch audit, continuous dates and original customer assertions with the SQLite reference after each scenario batch, including negative batch tests and an injected pre-commit failure. The fixture was not substituted with a different generator or hand-authored examples. The only notebook adaptation was wrapping the existing cases iterator to show per-scenario progress; the loader, input batches and parity assertions were unchanged.

## Observed scenario results

All tables were created in a new isolated synthetic namespace `workspace.mj_review_delta_20261223`. Each test had a fresh ledger, without overwriting prior objects.

| # | Scenario | Observed result | Ledger suffix |
|---:|---|---|---|
| 1 | `idempotent_replay` | PASS | `mj_p2_62b071f1fd_01` |
| 2 | `conflicting_replay_rejected` | PASS | `mj_p2_62b071f1fd_02` |
| 3 | `daily_updates_preserve_keys_and_reconcile` | PASS | `mj_p2_62b071f1fd_03` |
| 4 | `late_sale_uses_event_date_not_capture_date` | PASS | `mj_p2_62b071f1fd_04` |
| 5 | `late_customer_change_repairs_affected_fact_keys` | PASS | `mj_p2_62b071f1fd_05` |
| 6 | `same_boundary_correction_preserves_version_key` | PASS | `mj_p2_62b071f1fd_06` |
| 7 | `delete_excludes_and_reinstatement_reuses_key` | PASS | `mj_p2_62b071f1fd_07` |
| 8 | `gap_rolls_back_batch` | PASS | `mj_p2_62b071f1fd_08` |
| 9 | `missing_dimension_rolls_back_and_holds_checkpoint` | PASS | `mj_p2_62b071f1fd_09` |
| 10 | `transient_failure_retries_identical_batch` | PASS | `mj_p2_62b071f1fd_10` |
| 11 | `calendar_continuous_across_missing_year` | PASS | `mj_p2_62b071f1fd_11` |
| 12 | `legacy_analytics_view` | PASS | `mj_p2_62b071f1fd_12` |
| 13 | `invalid_discount_rolls_back` | PASS | `mj_p2_62b071f1fd_13` |
| 14 | `missing_customer_history_before_first_version` | PASS | `mj_p2_62b071f1fd_14` |
| 15 | `foreign_keys_and_date_coverage` | PASS | `mj_p2_62b071f1fd_15` |
| 16 | `months_without_sales_present_in_calendar` | PASS | `mj_p2_62b071f1fd_16` |
| 17 | `dimension_versions_and_boundary` | PASS | `mj_p2_62b071f1fd_17` |
| 18 | `unchanged_assertion_does_not_create_version` | PASS | `mj_p2_62b071f1fd_18` |
| 19 | `retroactive_event_restores_redundant_boundary` | PASS | `mj_p2_62b071f1fd_19` |
| 20 | `future_move_not_current` | PASS | `mj_p2_62b071f1fd_20` |
| 21 | `same_value_correction_merges_and_rekeys` | PASS | `mj_p2_62b071f1fd_21` |
| 22 | `source_event_and_batch_audit` | PASS | `mj_p2_62b071f1fd_22` |
| 23 | `full_original_snapshot_and_replay` | PASS | `mj_p2_62b071f1fd_23` |

## Published dimensional views and reconciliation

A separate notebook cell invoked the existing `publish_views` function on the successful original fixture ledger, then checked the actual published active fact view, other dimensional views, Delta metadata and transaction history. The cell completed in 18 seconds with status **Cell succeeded**, printing `EXACT FIXTURE + DIMENSIONAL VIEWS: PASS`.

| Control | Native actual | Expected reference |
|---|---:|---:|
| Active sales | 1,800 | 1,800 |
| Distinct sales | 1,800 | 1,800 |
| Gross cents | 180,473,545 | 180,473,545 |
| Net cents (fixed-point half-even) | 169,915,937 | 169,915,937 |
| Customer versions | 100 | 100 |
| Product rows | 40 | 40 |
| Channels | 3 | 3 |
| Calendar dates | 730 | 730 |
| Batch audit rows | 1 | 1 |
| Current customers | 100 | 100 |
| Customer assertions | 100 | 100 |
| Fact analytics view | 1,800 | 1,800 |
| Immutable ledger event count | 1,940 | 1,940 |

The net amount agrees with the Phase 1 *incremental* fixed-point reference; the known legacy floating-point one-cent discrepancy remains explicitly documented in the original warehouse readme. No tolerance was used to hide it.

The namespace contains the generated `demo_62b071f1fd_*` dimensional views (customer, product, fact sales, active sales, current customer, assertion, date, batch, channel, compatibility analytics), linked to the actual synthetic ledger. `DESCRIBE DETAIL` returned format **delta**, two files, 84,735 bytes. `DESCRIBE HISTORY` returned:

- Version 0: `CREATE TABLE`.
- Version 1: `MERGE` — 1,940 source rows and 1,940 inserted/output rows, 0 updated, 0 deleted, 2 target files added; executionTimeMs 1,285, rewriteTimeMs 1,254, materializeSourceTimeMs 6.
- No version 2 after the exact snapshot replay; the replay did not insert duplicate events or add a durable commit.

These are real Delta metadata and transaction metrics, not estimates.

## Reproduce

Use the committed [loader](delta_loader.py), [native parity harness](native_parity.py), and [exact-fixture notebook entry](native_notebook_entry.py) in an authorized sandbox. The notebook entry is a reusable form of the fixture verification and execution used in this run, with temporary-directory cleanup; the execution above used the exact published loader/harness directly. Create a fresh dedicated schema, clone both pinned Git folders, and call `run_exact(spark, project_path, original_path, catalog_schema)`. Assert 23 PASS and retain the JSON output. After that, call `publish_views(spark, full_original_ledger, new_prefix)`, query control totals and inspect `DESCRIBE DETAIL/HISTORY`.

Design: immutable atomic Delta ledger plus logical dimensional views, not a physically materialized Delta star schema, production migration, source CDC integration, concurrent writers or SLA test. Canonical parity checks business outputs rather than asserting SQLite-specific surrogate values, transaction/storage internals or physical table implementations are identical.
