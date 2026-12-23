-- Databricks SQL warehouse; run in an isolated approved schema.
-- Replace schema name only. Never run on client/production data.
CREATE SCHEMA IF NOT EXISTS mj_review_benchmark;
USE SCHEMA mj_review_benchmark;
SET use_cached_result = false;
-- Precisely ten million deterministic synthetic facts. Exact integer arithmetic.
CREATE OR REPLACE TABLE sales_10m USING DELTA AS
SELECT id AS sale_id,
       CAST(pmod(xxhash64(id, 11),365) AS INT) AS day,
       CAST(pmod(xxhash64(id, 22),20) AS INT) AS store,
       CAST(pmod(xxhash64(id, 33),8) AS INT) AS category,
       CAST(1+pmod(xxhash64(id, 44),7) AS BIGINT) AS qty,
       CAST((1+pmod(xxhash64(id,44),7))*(100+pmod(xxhash64(id,55),24900)) AS BIGINT) AS net_cents
FROM range(10000000);
SELECT COUNT(*) AS fact_rows, SUM(qty) AS qty, SUM(net_cents) AS net_cents FROM sales_10m;
CREATE OR REPLACE TABLE sales_daily USING DELTA AS
SELECT day,store,category,SUM(qty) AS qty,SUM(net_cents) AS net_cents
FROM sales_10m GROUP BY day,store,category;
SELECT COUNT(*) AS aggregate_rows,SUM(qty) AS qty,SUM(net_cents) AS net_cents FROM sales_daily;
-- Exact equivalence across all three distinct worksets. Expect zero rows.
WITH windows AS (SELECT * FROM VALUES ('14_day',351),('90_day',275),('365_day',0) AS w(workload,lo)),
raw AS (SELECT workload,store,category,sum(qty) qty,sum(net_cents) net_cents
 FROM sales_10m CROSS JOIN windows WHERE day>=lo AND day<365 GROUP BY workload,store,category),
agg AS (SELECT workload,store,category,sum(qty) qty,sum(net_cents) net_cents
 FROM sales_daily CROSS JOIN windows WHERE day>=lo AND day<365 GROUP BY workload,store,category),
diff1 AS (SELECT * FROM raw EXCEPT ALL SELECT * FROM agg),
diff2 AS (SELECT * FROM agg EXCEPT ALL SELECT * FROM raw)
SELECT 'raw_only' AS side,* FROM diff1 UNION ALL SELECT 'aggregate_only',* FROM diff2;
