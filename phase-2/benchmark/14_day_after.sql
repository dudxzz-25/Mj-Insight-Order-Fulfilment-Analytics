-- MJ_P2 14_day after
SELECT store,category,SUM(qty) AS qty,SUM(net_cents) AS net_cents
FROM mj_review_benchmark.sales_daily
WHERE day>=351 AND day<365
GROUP BY store,category ORDER BY store,category;
