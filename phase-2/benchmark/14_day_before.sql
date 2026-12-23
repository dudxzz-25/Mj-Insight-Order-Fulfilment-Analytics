-- MJ_P2 14_day before
SELECT store,category,SUM(qty) AS qty,SUM(net_cents) AS net_cents
FROM mj_review_benchmark.sales_10m
WHERE day>=351 AND day<365
GROUP BY store,category ORDER BY store,category;
