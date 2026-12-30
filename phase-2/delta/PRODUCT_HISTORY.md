# Product category history — final written review (2026-12-30)

**Requested change:** keep sales under the product category valid on the sale date, not the latest category at report time.

## Implementation and downstream impact

`product_sql` now derives SCD Type 2 product versions from immutable assertions, with a deterministic `product_key` (`product_id|effective_from`), effective start and exclusive end. `fact_sql` resolves the version as of the sale date and exposes `product_key` and `product_category`; `checks_sql` and load preflight reject missing date coverage or undated changes to an existing product. The published fact/active/analytics views carry the new fields; `dim_product` becomes version-grained and `product_current` is a separate current-state view.

The physical Delta ledger schema, event digests, CDC checkpoint, sequence-gap behavior, original SQLite reference, Power BI artifacts and prior run evidence are unchanged. Consumers must join historical facts to `dim_product` by **product_key**, not product_id (which is no longer unique in that view). Republish the views with `publish_views` and update dependent materialized aggregates/model relationships before release. Power BI imports and closed historical partitions would also need targeted reprocessing if a retroactive assertion changes their facts. No such consumer deployment has been made.

### Input contract and boundaries

- New product changes specify the actual business-effective date, independently of ingestion sequence. For example:

```json
{"seq":4,"type":"product","product_id":8,"product_name":"Widget","category":"Home","effective_from":"2025-03-01"}
```

- A legacy undated initial assertion represents the unknown-start baseline, mapped to `0001-01-01` only in the view. This is a sentinel, not an inferred historical effective date. Existing NULL values and original payload hashes remain unchanged; exact replays still match. New undated updates to known products are rejected before MERGE. If existing legacy history contains several undated versions, the latest assertion for that baseline wins; actual preexisting category changes cannot be recovered without authoritative effective-dated source data.
- The sale-date join uses the half-open range `effective_from <= sale_date < effective_to`; NULL end means open-ended. Thus a sale on the change date uses the new version. A later ingested retroactive assertion splits the correct prior interval; a higher-sequence correction to the same boundary replaces that assertion. Redundant consecutive identical name/category values collapse without deleting their ledger assertions, so later corrections can restore a boundary. Future-dated rows do not enter the current view early.
- Missing product coverage is rejected rather than silently dropping facts. Sale date or product changes resolve again from the latest full sale image. A DELETE keeps its previous full image and historical category for audit, but is excluded from active sales.

### Example (synthetic events)

| Sale date | Product | Category on sale date | Product version key |
|---|---|---|---|
| 2025-02-03 | 8 | Tech | `8\|0001-01-01` |
| 2025-02-28 | 8 | Tech | `8\|0001-01-01` |
| 2025-03-01 | 8 | Home | `8\|2025-03-01` |

With two units at USD 20 each and a 10% discount per sale, three facts remain three: Tech net 7,200 cents, Home net 3,600 cents, total 10,800 cents. A later category change alone does not alter total sales.

## Evidence and reproduction

Actual local execution on 30 December: **22 unittest tests passed** (10 original payload/SQL contracts, 10 new product/load scenarios, one deliberate local race counterexample, and one legacy-parity test containing 23 named subcases). The compatibility test includes the original byte-identical 1,940-event fixture and replay, verified against the original reference for facts, customer/product dimensions, events, batches and customer assertions. Calendar generation and native Delta internals are excluded from this local adapter. See [actual local output](product_history_local_tests.txt). The full offline repository runner passed as well.

```sh
python -m unittest discover -s phase-2/delta -v
# Include the prior exact synthetic snapshot and replay if available:
MJ_DEMO_RAW=/path/to/original/synthetic/raw python -m unittest discover -s phase-2/delta -v
python run_qa.py
```

The local adapter executes the loader's actual preflight and window/temporal SQL in SQLite with small scalar syntax translations and a simulated insert-only MERGE. This is not PySpark/Delta execution. The new native entry point uses the same business assertions against fresh synthetic Delta ledgers and additionally checks the published product/fact/current views:

```python
# In an authorized nonproduction Spark notebook, from the checked-out repository:
import sys
sys.path.insert(0, "/path/to/repository/phase-2/delta")
from test_product_history import run_native
run_native(spark, "approved_catalog.approved_schema")
```

It creates fresh tables without dropping existing objects. **This native rerun is pending.** The historical 23/23 native results apply to the original loader before this change, not to the new product history or concurrent writers. No commercial Free Edition execution or paid compute has been initiated. The new native suite and original exact-fixture native parity runner can be executed in an authorized workspace before production acceptance.

## Operational notes

The checkpoint still expects an explicit **dense CDC position**, not an Oracle sequence-generated surrogate; a raw sequence gap blocks the whole batch before MERGE. See [operations and recovery](OPERATIONS.md) for gap classification and writer serialization. The deliberate local race test illustrates why a single-writer guarantee is mandatory; it is a simulated stale-check interleaving, not an observed Delta concurrency outcome.
