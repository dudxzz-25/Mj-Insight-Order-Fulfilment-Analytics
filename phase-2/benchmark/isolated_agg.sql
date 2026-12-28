-- PREPARED ONLY; no isolated cost execution is claimed.
-- Replace approved_catalog.approved_schema with an authorized synthetic sandbox.
-- Run exactly these 18 statements in this variant-only UTC hour; set use_cached_result=false BEFORE the hour.
-- Never start a paid warehouse/trial; use approved assessment compute.

SELECT 'mj_iso_agg_14d_warmup' AS run_tag, store, category, SUM(qty) AS qty, SUM(net_cents) AS net_cents FROM approved_catalog.approved_schema.sales_daily WHERE day>=351 AND day<365 GROUP BY store,category ORDER BY store,category;
SELECT 'mj_iso_agg_90d_warmup' AS run_tag, store, category, SUM(qty) AS qty, SUM(net_cents) AS net_cents FROM approved_catalog.approved_schema.sales_daily WHERE day>=275 AND day<365 GROUP BY store,category ORDER BY store,category;
SELECT 'mj_iso_agg_365d_warmup' AS run_tag, store, category, SUM(qty) AS qty, SUM(net_cents) AS net_cents FROM approved_catalog.approved_schema.sales_daily WHERE day>=0 AND day<365 GROUP BY store,category ORDER BY store,category;
SELECT 'mj_iso_agg_14d_r1' AS run_tag, store, category, SUM(qty) AS qty, SUM(net_cents) AS net_cents FROM approved_catalog.approved_schema.sales_daily WHERE day>=351 AND day<365 GROUP BY store,category ORDER BY store,category;
SELECT 'mj_iso_agg_90d_r1' AS run_tag, store, category, SUM(qty) AS qty, SUM(net_cents) AS net_cents FROM approved_catalog.approved_schema.sales_daily WHERE day>=275 AND day<365 GROUP BY store,category ORDER BY store,category;
SELECT 'mj_iso_agg_365d_r1' AS run_tag, store, category, SUM(qty) AS qty, SUM(net_cents) AS net_cents FROM approved_catalog.approved_schema.sales_daily WHERE day>=0 AND day<365 GROUP BY store,category ORDER BY store,category;
SELECT 'mj_iso_agg_14d_r2' AS run_tag, store, category, SUM(qty) AS qty, SUM(net_cents) AS net_cents FROM approved_catalog.approved_schema.sales_daily WHERE day>=351 AND day<365 GROUP BY store,category ORDER BY store,category;
SELECT 'mj_iso_agg_90d_r2' AS run_tag, store, category, SUM(qty) AS qty, SUM(net_cents) AS net_cents FROM approved_catalog.approved_schema.sales_daily WHERE day>=275 AND day<365 GROUP BY store,category ORDER BY store,category;
SELECT 'mj_iso_agg_365d_r2' AS run_tag, store, category, SUM(qty) AS qty, SUM(net_cents) AS net_cents FROM approved_catalog.approved_schema.sales_daily WHERE day>=0 AND day<365 GROUP BY store,category ORDER BY store,category;
SELECT 'mj_iso_agg_14d_r3' AS run_tag, store, category, SUM(qty) AS qty, SUM(net_cents) AS net_cents FROM approved_catalog.approved_schema.sales_daily WHERE day>=351 AND day<365 GROUP BY store,category ORDER BY store,category;
SELECT 'mj_iso_agg_90d_r3' AS run_tag, store, category, SUM(qty) AS qty, SUM(net_cents) AS net_cents FROM approved_catalog.approved_schema.sales_daily WHERE day>=275 AND day<365 GROUP BY store,category ORDER BY store,category;
SELECT 'mj_iso_agg_365d_r3' AS run_tag, store, category, SUM(qty) AS qty, SUM(net_cents) AS net_cents FROM approved_catalog.approved_schema.sales_daily WHERE day>=0 AND day<365 GROUP BY store,category ORDER BY store,category;
SELECT 'mj_iso_agg_14d_r4' AS run_tag, store, category, SUM(qty) AS qty, SUM(net_cents) AS net_cents FROM approved_catalog.approved_schema.sales_daily WHERE day>=351 AND day<365 GROUP BY store,category ORDER BY store,category;
SELECT 'mj_iso_agg_90d_r4' AS run_tag, store, category, SUM(qty) AS qty, SUM(net_cents) AS net_cents FROM approved_catalog.approved_schema.sales_daily WHERE day>=275 AND day<365 GROUP BY store,category ORDER BY store,category;
SELECT 'mj_iso_agg_365d_r4' AS run_tag, store, category, SUM(qty) AS qty, SUM(net_cents) AS net_cents FROM approved_catalog.approved_schema.sales_daily WHERE day>=0 AND day<365 GROUP BY store,category ORDER BY store,category;
SELECT 'mj_iso_agg_14d_r5' AS run_tag, store, category, SUM(qty) AS qty, SUM(net_cents) AS net_cents FROM approved_catalog.approved_schema.sales_daily WHERE day>=351 AND day<365 GROUP BY store,category ORDER BY store,category;
SELECT 'mj_iso_agg_90d_r5' AS run_tag, store, category, SUM(qty) AS qty, SUM(net_cents) AS net_cents FROM approved_catalog.approved_schema.sales_daily WHERE day>=275 AND day<365 GROUP BY store,category ORDER BY store,category;
SELECT 'mj_iso_agg_365d_r5' AS run_tag, store, category, SUM(qty) AS qty, SUM(net_cents) AS net_cents FROM approved_catalog.approved_schema.sales_daily WHERE day>=0 AND day<365 GROUP BY store,category ORDER BY store,category;
