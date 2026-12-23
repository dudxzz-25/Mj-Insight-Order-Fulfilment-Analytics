-- Run after the controlled trials, in the same workspace. Replace the timestamps
-- and warehouse ID with the actual isolated execution window/ID.
-- The placeholders are named SQL parameters in Databricks SQL.
SELECT statement_id, start_time, end_time, execution_status,
       total_duration_ms, execution_duration_ms, read_rows, read_bytes,
       produced_rows, from_result_cache, compute.warehouse_id AS warehouse_id
FROM system.query.history
WHERE compute.warehouse_id = :warehouse_id
  AND start_time >= :start_utc AND start_time < :end_utc
ORDER BY start_time;

-- Billing usage is warehouse/interval level, not a guaranteed per-query cost.
-- Run only if accessible. Retain original units; never replace missing cost with zero.
SELECT u.usage_start_time,u.usage_end_time,u.sku_name,u.usage_unit,
       SUM(u.usage_quantity) AS usage_quantity,
       p.currency_code,
       SUM(u.usage_quantity * p.pricing.default) AS estimated_list_cost
FROM system.billing.usage u
LEFT JOIN system.billing.list_prices p
  ON u.cloud=p.cloud AND u.sku_name=p.sku_name AND u.usage_unit=p.usage_unit
 AND u.usage_start_time>=p.price_start_time
 AND (p.price_end_time IS NULL OR u.usage_start_time<p.price_end_time)
WHERE u.usage_metadata.warehouse_id=:warehouse_id
 AND u.usage_start_time < :end_utc AND u.usage_end_time > :start_utc
GROUP BY u.usage_start_time,u.usage_end_time,u.sku_name,u.usage_unit,p.currency_code
ORDER BY u.usage_start_time;
