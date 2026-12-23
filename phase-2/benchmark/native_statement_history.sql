-- Extract the exact 36 historical statements from the 2026-12-23 benchmark.
-- This query produced 36 visible csv_record rows on Databricks at 16:09 GMT-03.
WITH tagged AS (
 SELECT regexp_extract(statement_text,'mj_p2_(warmup|r[1-5])_(14d|90d|365d)_(raw|agg)',0) AS tag,
 statement_id, total_duration_ms, execution_duration_ms, read_rows, read_bytes, produced_rows, from_result_cache
 FROM system.query.history
 WHERE start_time >= TIMESTAMP '2026-12-23T18:40:00Z' AND start_time < TIMESTAMP '2026-12-23T18:41:30Z'
)
SELECT concat_ws(',',tag,statement_id,CAST(total_duration_ms AS STRING),CAST(execution_duration_ms AS STRING),CAST(read_rows AS STRING),CAST(read_bytes AS STRING),CAST(produced_rows AS STRING),CAST(from_result_cache AS STRING)) AS csv_record
FROM tagged WHERE tag <> '' ORDER BY tag;
