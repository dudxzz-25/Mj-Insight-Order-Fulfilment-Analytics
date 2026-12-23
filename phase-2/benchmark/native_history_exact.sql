-- Native tagged benchmark system history; executed after data became visible.
-- Keep the actual interval and run-tag prefix isolated. Use a different UTC window for a new run.
SET use_cached_result = false;
WITH tagged AS (
SELECT regexp_extract(statement_text,'mj_p2_(warmup|r[1-5])_(14d|90d|365d)_(raw|agg)',0) AS tag,statement_id,total_duration_ms,execution_duration_ms,read_rows,read_bytes,produced_rows,from_result_cache
FROM system.query.history
WHERE start_time >= TIMESTAMP '2026-12-23T18:40:00Z' AND start_time < TIMESTAMP '2026-12-23T18:41:30Z'
), measured AS (SELECT *,regexp_extract(tag,'_(14d|90d|365d)_',1) AS workload,regexp_extract(tag,'_(raw|agg)$',1) AS variant FROM tagged WHERE tag RLIKE '^mj_p2_r[1-5]_')
SELECT workload,variant,count(*) AS n,count(DISTINCT tag) AS unique_tags,percentile(total_duration_ms,0.5) AS median_total_ms,percentile(execution_duration_ms,0.5) AS median_exec_ms,min(read_rows) AS read_rows_min,max(read_rows) AS read_rows_max,min(read_bytes) AS read_bytes_min,max(read_bytes) AS read_bytes_max,min(produced_rows) AS produced_rows_min,max(produced_rows) AS produced_rows_max,count_if(from_result_cache=true) AS cached_runs,count_if(from_result_cache=false) AS uncached_runs FROM measured GROUP BY workload,variant ORDER BY workload,variant;
WITH tagged AS (SELECT regexp_extract(statement_text,'mj_p2_(warmup|r[1-5])_(14d|90d|365d)_(raw|agg)',0) AS tag,statement_id FROM system.query.history WHERE start_time >= TIMESTAMP '2026-12-23T18:40:00Z' AND start_time < TIMESTAMP '2026-12-23T18:41:30Z') SELECT count(*) AS total_runs,count(DISTINCT tag) AS unique_tags,count_if(tag LIKE 'mj_p2_warmup_%') AS warmup_runs FROM tagged WHERE tag<>'';

-- Read-only availability diagnostic (do not infer zeros as actual cost).
SELECT COUNT(*) AS usage_rows,MAX(usage_start_time) AS newest_usage_start FROM system.billing.usage;
