# 04 — Ecommerce data warehouse: moving the demo into production

**Source:** [ecommerce-datawarehouse](https://github.com/dudxzz-25/ecommerce-datawarehouse), commit `e0221d69953b644c49a9501d0c3af6a1165965c8`. This review concerns the published synthetic local demo, not an existing production deployment. The original repository remains unchanged.

## Executive technical answer

I would retain the star schema and the sale-level business grain but replace destructive full reloads with a replayable, transactional incremental pipeline. Facts would use stable source business keys and upserts; customer geography would be an effective-dated Type 2 dimension. The warehouse would resolve the customer surrogate at the sale's business event date, not its ingestion date or the customer's current state. The checkpoint advances only when all related dimensional and fact changes, reconciliation checks and audit metadata commit. This avoids data loss on restart, duplicated revenue on retry, and historical sales being reassigned when a customer moves.

## 1. Assessment of the actual demo

| Component | Current behavior | Production change |
|---|---|---|
| `src/load_dw.py` | Reads three CSVs into Pandas and rebuilds dimensional tables; uses fresh surrogate keys and inner joins with a count guard | Snapshot once; stage CDC changes, maintain stable keys, resolve dependencies and merge atomically |
| `sql/schema.sql` | Drops/recreates fact and dimension tables | Versioned, non-destructive migrations; transactional DML |
| `fact_sales.sale_id` | Unique source sale identifier | Retain unique key and use it for idempotent upsert; for line-grain source use composite source order/line key instead |
| `dim_customer.customer_id` | One unique record per customer with state | Multiple effective-dated versions; unique customer ID/date, one open version |
| Product/channel | Rebuilt from snapshot | Stable natural-key mapping; product Type 1 unless history is required |
| Calendar | Dates observed in sales | Complete continuous calendar, including zero-sale periods |
| Monetary values | SQLite REAL plus Pandas rounding | Exact fixed-point storage with formally approved precision and rounding |
| Tests | Basic fact count and load count agreement | Deterministic integration tests, event and aggregate reconciliation, failure and restart tests |

I ran the original generator, loader and original unittest on the pinned source. It generated 100 customers, 40 products and 1,800 sales; original gross amount was 1,804,735.45 and net was 1,699,159.38; the original single test passed and the foreign-key check was empty.

## 2. Daily changes and reliable checkpointing

Instead of extracting based on sale_date, extract changes by durable commit/log position (for example Oracle CDC position plus a unique event identity). A sale dated last week but committed today belongs in today's extract; its fact still retains last week's business date. Change time and business time are different.

```mermaid
flowchart LR
    A[ERP source change log] --> B[Immutable staged events]
    B --> C[Validate keys, types and sequence]
    C --> D[Resolve dimensions and effective dates]
    D --> E[Upsert or tombstone facts]
    E --> F[Reconcile counts, money and FK integrity]
    F --> G[Atomic commit and checkpoint]
    C --> H[Reject batch / alert]
    F --> H
    G --> I[Certified analytics view]
```

1. Onboard with a source-consistent snapshot and a corresponding log boundary. Establish a durable sequence/token and capture all subsequent changes without a gap.
2. Daily, read from the committed low watermark to a fixed high watermark. Persist immutable raw events with source identity, operation, business effective time and source commit position. Do not acknowledge a source offset early.
3. Deduplicate by immutable event identity; validate schema, numeric precision, source primary keys and referential dependencies. Ensure the staged dimensions needed by the sales are available.
4. In a transaction, resolve stable dimension keys and apply full-image fact UPSERTs using sale_id; corrections update the same row and surrogate. A deletion is a tombstone, excluded from certified active-sales reporting; reinstatement updates the same key. Partial updates require a separately defined patch contract rather than being interpreted as complete images.
5. Reconcile inserted/updated/deleted counts and signed monetary movements against source changes, plus distinct keys, FK integrity and SCD interval integrity. Record control totals and lineage; commit data and watermark together. On any failure, roll back and retry the same immutable batch.
6. Alert on gaps, duplicate event IDs with differing payloads, stale source positions, unresolved keys, unacceptable reconciliation variance or source schema changes. Publish only committed data, then refresh affected semantic model partitions.

The local implementation consumes a contiguous, immutable integer sequence as its adapter contract. Actual Oracle SCNs are not assumed to be contiguous: a production connector would map source positions to a durable ordered stream including event identity (or retain original position plus an ordinal); no connector is implemented here. When log CDC is unavailable, use an overlap window on reliable updated_at timestamps with deterministic tie-breaking, immutable source versions and upsert deduplication; extract deletes separately. A mere maximum order date, or a timestamp alone without overlap and tie handling, is insufficient. The initial snapshot and CDC handoff need testing under source concurrency.

## 3. Late orders and customer moves

The demo contains state rather than a separate region lookup. I use state as the geographic attribute; a production region hierarchy would have its own governed mapping and effective-history requirements.

| Customer | State | Effective from (inclusive) | Effective to (exclusive) | Key |
|---|---|---|---|---|
| C7 | SP | 2025-01-01 | 2025-03-01 | K1 |
| C7 | RJ | 2025-03-01 | Current | K2 |

A February sale received in April links to K1; a sale on or after March 1 links to K2. A late correction that C7 moved to MG on February 1 splits K1's interval and creates a new version until March 1. Already loaded sales in the affected interval are re-keyed using the sale date, preserving amount and sale identity. An event at an existing effective boundary corrects that version without replacing its key.

This implements valid-time Type 2 history for customer name and geography. Reports can choose historical geography (join through fact customer_key) or current geography (explicit natural-key join to customer_current). Those are distinct analytical definitions and should never be silently mixed. Effective dates have day grain; if several real moves can occur in a day, use timezone-normalized effective timestamps with a deterministic source order. For formal point-in-time audit of what was known at a past reporting date, extend to bitemporal history; this prototype models business-valid time, not full system-time history.

If the correct historical customer/product is unavailable, reject and hold the checkpoint rather than dropping the fact or inventing a state. Production recovery needs a governed dependency remediation/backfill workflow with the immutable blocked event retained; the prototype deliberately does not implement such an operational workflow. Do not replace an already committed event's payload.

## 4. Executable implementation

| File | Responsibility |
|---|---|
| [schema.sql](production_reference/schema.sql) | Non-destructive SQLite schema, stable keys, interval constraints, financial precision, audit tables and active/compatibility views |
| [load_dw.py](production_reference/load_dw.py) | Atomic incremental event processing, content-hash replay detection, SCD2 split and historical key repair, fixed-point arithmetic |
| [bootstrap_demo.py](production_reference/bootstrap_demo.py) | Converts original synthetic snapshot into initial immutable full-image events |
| [test_incremental.py](production_reference/test_incremental.py) | Integration tests using disposable databases |
| [test_results.txt](test_results.txt) | Captured successful test execution, including full original synthetic fixture |

The reference is Python standard library + SQLite, so it runs independently of Oracle credentials. From this folder:

```bash
cd production_reference
python -m unittest -v test_incremental
# Optional full fixture: generate the three raw CSVs using the original project.
MJ_DEMO_RAW=/absolute/path/to/original/data/raw python -m unittest -v test_incremental
python bootstrap_demo.py /absolute/path/to/original/data/raw reference.db
python load_dw.py reference.db events.json
```

For Windows PowerShell use `$env:MJ_DEMO_RAW = "C:\path\to\data\raw"` before unittest. The last command expects a JSON array of events starting at the next checkpoint or including identical already committed events. A sale upsert contains the complete source image: seq, type, op, sale_id, customer_id, product_id, sale_date, channel, quantity, unit_price, discount_pct. A customer event contains seq, type, customer_id, customer_name, state, effective_from; a product event contains seq, type, product_id, product_name, category. The synthetic snapshot adapter assumes each original customer attribute is valid from the earliest synthetic sale; that is a fixture convention, not a reconstruction of unavailable historical customer records.

## 5. Test evidence and numerical reconciliation

**23 integration tests passed**, with the optional full-source fixture included. The suite covers daily updates, same-key stability, replay and conflicting replay, gap detection, atomic rollback, identical retry after injected failure, missing dependencies, invalid discount, deletion/reinstatement, effective date boundary, late facts, retroactive dimension correction, complete calendar coverage and FK checks, compatibility view, and audit metadata.

| Control total | Original demo | Incremental reference |
|---|---:|---:|
| Active sales | 1,800 | 1,800 |
| Customers / products | 100 / 40 | 100 / 40 |
| Gross amount | 1,804,735.45 | 1,804,735.45 |
| Net amount | 1,699,159.38 | 1,699,159.37 |
| Foreign-key violations | 0 | 0 |
| Snapshot replay | Not an incremental feature | 0 additional events |

The net one-cent difference is real and explicitly reconciled: the original rounds floating-point values in Pandas, while the new reference rounds exact fixed-point half-even amounts per sale. Three individual sales differ: sale 174, 312.53 → 312.52; sale 297, 312.53 → 312.52; sale 1444, 172.99 → 173.00. Their net delta is -0.01. Production migration must obtain finance approval for the rounding policy, or preserve the legacy policy where contractual reconciliation demands it. Do not conceal the discrepancy with a tolerance. Store cents and basis points canonically; the compatibility view exposes decimal-like amounts for existing report consumers.

## 6. Production hardening and release gates

| Area | Required before production |
|---|---|
| Source contract | Confirm sale/order-line grain, source IDs, immutable CDC positions, delete semantics, currencies, timezone and effective-date policy |
| Engine / scale | Use enterprise database and versioned migrations; bulk staged SQL MERGE, locking or isolation, partition large facts, index natural/effective keys, batch-repair affected intervals |
| Migration | Shadow-load initial snapshot, preserve or remap existing surrogate references, compare per-sale and per-day totals, validate cents and rounding, run old/new pipelines in parallel |
| Reliability | Crash injection, concurrent extraction testing, source restart, CDC retention, backup/restore rehearsal, deterministic replays and large batch performance benchmarks |
| Observability | Batch ID, source position, extraction lag, row-level reject reasons, counts by operation, control totals, FK failures, workload duration; alert and runbook for failure |
| Security | Least-privilege service user, secrets manager, TLS, access to staging and PII restricted, retention and audit policies |
| BI delivery | Certified active-fact view, historical/current geography explicitly labeled, refresh all affected historical partitions for late corrections, data-completeness timestamp |
| Acceptance | No duplicate business keys, no SCD overlap, no orphan facts, source reconciliation at detail and aggregate grain, approved rounding, successful recovery and SLA agreed with owners |

The prototype proves correctness of key incremental patterns in a local controlled environment. It does not constitute production deployment, live ERP CDC integration, tested large-scale concurrency or operational SLA. Those are release gates, not assumed achievements.

## QA improvements: repeated and future customer changes
A source assertion table retains each effective-date full image, including identical attributes, while the materialized SCD2 dimension collapses adjacent equal name/state intervals. This avoids redundant versions without discarding information needed by a later retroactive correction. If historical corrections merge versions, the retained interval keeps its existing surrogate where possible; re-key dependent facts transactionally before retiring redundant versions. Existing source assertions, transactional event hashes, and checkpoint semantics remain intact.

The current-customer view selects the interval valid on the current UTC calendar date, rather than merely the last open-ended interval; a scheduled future move therefore does not appear early. Historical reports should use an explicitly provided reporting as-of date and half-open interval instead. Four additional integration tests passed: no-op assertion, retroactive restoration of a previously redundant boundary, future-dated move, and correction merging/re-keying. The fixture gross/net totals and rounding reconciliation are unchanged. Existing reference databases from the earlier schema deliberately require fresh replay from the original immutable events; this is not a production in-place migration.
