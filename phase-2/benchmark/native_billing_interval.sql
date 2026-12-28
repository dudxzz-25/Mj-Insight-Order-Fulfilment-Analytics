-- Executed on 2026-12-28 against native billing system tables.
-- Replace :warehouse_id with the SQL warehouse that ran the tagged benchmark.
-- The recorded interval overlaps setup and all timed runs; do not prorate it as individual query cost.
SELECT u.usage_start_time,u.usage_end_time,u.sku_name,u.usage_unit,
       SUM(u.usage_quantity) AS usage_quantity,p.currency_code,
       COUNT(*) AS billing_records,COUNT_IF(p.pricing.default IS NULL) AS missing_price_rows,
       SUM(u.usage_quantity*p.pricing.default) AS estimated_list_cost
FROM system.billing.usage u
LEFT JOIN system.billing.list_prices p
  ON u.cloud=p.cloud AND u.sku_name=p.sku_name AND u.usage_unit=p.usage_unit
 AND u.usage_start_time>=p.price_start_time
 AND (p.price_end_time IS NULL OR u.usage_start_time<p.price_end_time)
WHERE u.usage_metadata.warehouse_id=:warehouse_id
 AND u.usage_start_time<TIMESTAMP '2026-12-23T18:42:00Z'
 AND u.usage_end_time>TIMESTAMP '2026-12-23T18:38:00Z'
GROUP BY u.usage_start_time,u.usage_end_time,u.sku_name,u.usage_unit,p.currency_code
ORDER BY u.usage_start_time,u.sku_name;
