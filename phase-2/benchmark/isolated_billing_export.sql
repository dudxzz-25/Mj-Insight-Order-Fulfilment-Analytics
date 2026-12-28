-- PROTOCOL ONLY — not executed. Use existing authorized warehouse only.
-- Two nonoverlapping whole UTC hours, one raw-only and one aggregate-only,
-- with identical workload counts; no setup, other SQL, querying telemetry, or
-- other workload during either interval. Wait until history and billing settle.
-- Run the two read-only exports AFTER both test hours have ended; no paid upgrade.
-- Set :start_utc and :end_utc for each measurement hour and :warehouse_id.
-- Use a UTC SQL session. Export first result as activity CSV, second as billing CSV.
SELECT compute.warehouse_id AS warehouse_id,statement_id,start_time,end_time,execution_status,
       regexp_extract(statement_text,'mj_iso_(raw|agg)_(14d|90d|365d)_(warmup|r[1-5])',0) AS tag,
       from_result_cache
FROM system.query.history
WHERE compute.warehouse_id=:warehouse_id
  AND start_time<CAST(:end_utc AS TIMESTAMP)
  AND (end_time IS NULL OR end_time>CAST(:start_utc AS TIMESTAMP))
ORDER BY start_time;
-- Each usage record may be matched against exactly one list-price interval.
WITH matched AS (
   SELECT u.usage_metadata.warehouse_id AS warehouse_id,u.record_id,u.usage_start_time,u.usage_end_time,u.usage_unit,u.usage_quantity,
          COUNT(p.sku_name) AS matching_prices,
          MAX(p.currency_code) AS currency_code,
          MAX(p.pricing.default) AS list_price
   FROM system.billing.usage u
   LEFT JOIN system.billing.list_prices p
     ON u.cloud=p.cloud AND u.sku_name=p.sku_name AND u.usage_unit=p.usage_unit
    AND u.usage_start_time>=p.price_start_time
    AND (p.price_end_time IS NULL OR u.usage_start_time<p.price_end_time)
   WHERE u.usage_metadata.warehouse_id=:warehouse_id
     AND u.usage_start_time<CAST(:end_utc AS TIMESTAMP)
     AND u.usage_end_time>CAST(:start_utc AS TIMESTAMP)
   GROUP BY u.usage_metadata.warehouse_id,u.record_id,u.usage_start_time,u.usage_end_time,u.usage_unit,u.usage_quantity
)
SELECT * FROM matched ORDER BY usage_start_time,record_id;
