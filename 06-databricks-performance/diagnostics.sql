-- Databricks SQL templates. Substitute authorized warehouse and table names.
-- System tables need separately granted read privileges. No mutations included.
-- 1. Locate representative slow statements; correlate to captured Power BI time/principal.
SELECT statement_id, start_time, execution_status, total_duration_ms,
       execution_duration_ms, compilation_duration_ms, waiting_at_capacity_duration_ms,
       read_rows, read_bytes, produced_rows, statement_text
FROM system.query.history
WHERE compute.warehouse_id = '<warehouse-id>'
  AND start_time >= current_timestamp() - INTERVAL 1 DAY
ORDER BY total_duration_ms DESC
LIMIT 50;

-- 2. Source latency trend (not whole-page latency). Separate BI/service principals.
SELECT CAST(start_time AS DATE) AS query_day, executed_by, COUNT(*) AS query_count,
       percentile_approx(total_duration_ms,0.5) AS p50_ms,
       percentile_approx(total_duration_ms,0.95) AS p95_ms,
       AVG(waiting_at_capacity_duration_ms) AS avg_queue_ms,
       SUM(read_bytes) AS total_read_bytes
FROM system.query.history
WHERE compute.warehouse_id = '<warehouse-id>'
  AND start_time >= current_timestamp() - INTERVAL 14 DAYS
  AND execution_status = 'FINISHED'
GROUP BY CAST(start_time AS DATE), executed_by
ORDER BY query_day, executed_by;

-- 3. Example schema: timestamp UTC and additive net amount in approved fixed precision.
-- Explain then profile actual representative query; date keys and dimensions must be mapped.
EXPLAIN FORMATTED
SELECT CAST(sale_timestamp AS DATE) AS sale_day, store_key, category_key,
       SUM(quantity) AS units, SUM(net_amount) AS net_sales
FROM demo_catalog.bi.fact_sales
WHERE sale_timestamp >= TIMESTAMP '2026-12-01 00:00:00'
  AND sale_timestamp <  TIMESTAMP '2026-12-15 00:00:00'
GROUP BY CAST(sale_timestamp AS DATE), store_key, category_key;

-- 4. Inspect file/table metadata (Delta; permissions may differ).
DESCRIBE DETAIL demo_catalog.bi.fact_sales;

-- 5. Billed usage by unit/SKU for the measured warehouse, including correction records.
-- This reports usage, not dollar cost; join applicable effective pricing and include cloud costs.
SELECT usage_date, sku_name, usage_unit, SUM(usage_quantity) AS billed_usage
FROM system.billing.usage
WHERE usage_metadata.warehouse_id = '<warehouse-id>'
  AND usage_date >= date_sub(current_date(),14)
GROUP BY usage_date, sku_name, usage_unit
ORDER BY usage_date, sku_name, usage_unit;
