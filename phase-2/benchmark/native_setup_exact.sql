-- Actual synthetic personal learning setup executed on 2026-12-23.
-- Replace names with a fresh isolated schema on reuse; do not overwrite an existing table.
CREATE SCHEMA IF NOT EXISTS workspace.mj_review_benchmark_20261223;
SET use_cached_result = false;
CREATE TABLE IF NOT EXISTS workspace.mj_review_benchmark_20261223.sales_10m USING DELTA AS
SELECT id AS sale_id,
CAST(pmod(xxhash64(id,11),365) AS INT) AS day,
CAST(pmod(xxhash64(id,22),20) AS INT) AS store,
CAST(pmod(xxhash64(id,33),8) AS INT) AS category,
CAST(1+pmod(xxhash64(id,44),7) AS BIGINT) AS qty,
CAST((1+pmod(xxhash64(id,44),7))*(100+pmod(xxhash64(id,55),24900)) AS BIGINT) AS net_cents
FROM range(10000000);
SELECT COUNT(*) AS fact_rows, SUM(qty) AS qty, SUM(net_cents) AS net_cents FROM workspace.mj_review_benchmark_20261223.sales_10m;
CREATE TABLE IF NOT EXISTS workspace.mj_review_benchmark_20261223.sales_daily USING DELTA AS
SELECT day,store,category,SUM(qty) AS qty,SUM(net_cents) AS net_cents FROM workspace.mj_review_benchmark_20261223.sales_10m GROUP BY day,store,category;
SELECT COUNT(*) AS aggregate_rows,SUM(qty) AS qty,SUM(net_cents) AS net_cents FROM workspace.mj_review_benchmark_20261223.sales_daily;
WITH windows AS (SELECT * FROM VALUES ('14_day',351),('90_day',275),('365_day',0) AS w(workload,lo)),
raw AS (SELECT workload,store,category,sum(qty) qty,sum(net_cents) net_cents FROM workspace.mj_review_benchmark_20261223.sales_10m CROSS JOIN windows WHERE day>=lo AND day<365 GROUP BY workload,store,category),
agg AS (SELECT workload,store,category,sum(qty) qty,sum(net_cents) net_cents FROM workspace.mj_review_benchmark_20261223.sales_daily CROSS JOIN windows WHERE day>=lo AND day<365 GROUP BY workload,store,category),
diff1 AS (SELECT * FROM raw EXCEPT ALL SELECT * FROM agg),
diff2 AS (SELECT * FROM agg EXCEPT ALL SELECT * FROM raw)
SELECT (SELECT count(*) FROM raw) AS raw_groups, (SELECT count(*) FROM agg) AS aggregate_groups, (SELECT count(*) FROM diff1)+(SELECT count(*) FROM diff2) AS differences;
