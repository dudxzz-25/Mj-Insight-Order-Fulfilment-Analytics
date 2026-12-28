# Delta CDC operations and recovery

The native run on 23 December 2026 validated 23/23 original scenarios using the unchanged exact-fixture generator and the single-ledger Delta implementation. This is the reproducible operating contract, not another Spark execution.

| Gate | Required evidence / action |
|---|---|
| Input admission | Immutable full-image CDC; one writer per ledger; validate schema, sequence, event hash, date-effective dimensions; retain the input and checksum. |
| Duplicate replay | Replaying an already committed sequence with the same digest is idempotent; conflicting digest or a sequence gap blocks the batch. Quarantine the original batch without rewriting events. |
| Failed transaction or client disconnect | Inspect the ledger and Delta history before retrying. Reconcile exact sequence range, row count and digests. Retry the identical immutable batch only; do not invent a new sequence or overwrite the ledger. |
| Late assertion or sale date move | Rebuild logical SCD intervals and resolve sale against its effective customer dimension; reconcile old/new groups, tombstones and active totals. |
| Hard deletion | Preserve the immutable DELETE event, exclude its current fact from active sales and retain the last full-image fact for audit. |
| Publication | Verify current ledger version, ledger sequence high-water mark, dimension overlap and orphan counts and canonical reference parity before releasing the view snapshot. |
| Recovery | Roll forward by a correct compensating CDC event. Any restore/rollback affecting history requires separate backup, approval and reconciliation; never VACUUM recoverable history as part of the demo. |

Use the captured [native parity](NATIVE_PARITY_2026-12-23.md) and [exact-fixture runner](native_notebook_entry.py). Preserve the versions, Spark/Delta runtime, namespace, fixture hashes, run IDs, test outcomes and error logs in the authorized evidence store. Validate writer serialization and actual permissions with the client before production use. This model intentionally uses a single Delta commit plus deterministic views; cross-table materialization, retention, writer locks, SLA, data governance and scale validation are production follow-ups, not assessed guarantees.
