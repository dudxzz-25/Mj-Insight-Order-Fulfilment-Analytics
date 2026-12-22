-- Native Oracle FreeSQL read-only synthetic fixture validation.
WITH scenario_seed AS (SELECT * FROM JSON_TABLE('[[1,"on_time_full",-2],[2,"exact_due_full",-2],[3,"late_full",-2],[4,"partial_overdue",-2],[5,"unshipped_overdue",-2],[6,"fully_cancelled",-2],[7,"partial_cancel_full",-2],[8,"partial_cancel_partial",-2],[9,"split_ship_on_time",-2],[10,"split_ship_last_late",-2],[11,"multi_line_all_on_time",-2],[12,"multi_line_one_late",-2],[13,"multi_line_one_cancelled",-2],[14,"partial_return",-2],[15,"full_return",-2],[16,"not_due_unshipped",3],[17,"not_due_early_full",3],[18,"future_shipment_excluded",-2],[19,"due_today_full",0],[20,"future_return_excluded",-2]]', '$[*]' COLUMNS (idx NUMBER PATH '$[0]', scenario VARCHAR2(80) PATH '$[1]', due_offset NUMBER PATH '$[2]'))),
line_seed AS (SELECT * FROM JSON_TABLE('[[1,1,10,0],[2,1,10,0],[3,1,10,0],[4,1,10,0],[5,1,10,0],[6,1,10,10],[7,1,10,3],[8,1,10,2],[9,1,10,0],[10,1,10,0],[11,1,6,0],[11,2,4,0],[12,1,6,0],[12,2,4,0],[13,1,6,0],[13,2,4,4],[14,1,10,0],[15,1,10,0],[16,1,10,0],[17,1,10,0],[18,1,10,0],[19,1,10,0],[20,1,10,0]]', '$[*]' COLUMNS (idx NUMBER PATH '$[0]', j NUMBER PATH '$[1]', qty NUMBER PATH '$[2]', cancel_qty NUMBER PATH '$[3]'))),
ship_seed AS (SELECT * FROM JSON_TABLE('[[1,1,-1,10],[2,1,0,10],[3,1,1,10],[4,1,-1,4],[7,1,-1,7],[8,1,-1,3],[9,1,-2,4],[9,1,0,6],[10,1,-2,4],[10,1,1,6],[11,1,-1,6],[11,2,0,4],[12,1,-1,6],[12,2,1,4],[13,1,0,6],[14,1,-2,10],[15,1,-2,10],[17,1,-4,10],[18,1,-1,4],[18,1,3,6],[19,1,0,10],[20,1,-1,10]]', '$[*]' COLUMNS (idx NUMBER PATH '$[0]', j NUMBER PATH '$[1]', day_offset NUMBER PATH '$[2]', qty NUMBER PATH '$[3]'))),
return_seed AS (SELECT * FROM JSON_TABLE('[[14,1,1,3],[15,1,1,10],[20,1,3,2]]', '$[*]' COLUMNS (idx NUMBER PATH '$[0]', j NUMBER PATH '$[1]', day_offset NUMBER PATH '$[2]', qty NUMBER PATH '$[3]'))),
expected_seed AS (SELECT * FROM JSON_TABLE('[[1,10,0,10,0,0,1,1,1,1],[2,10,0,10,0,0,1,1,1,1],[3,10,0,10,0,0,1,1,0,0],[4,10,0,4,6,0,0.4,1,0,0],[5,10,0,0,10,0,0,1,0,0],[6,10,10,0,0,0,null,0,0,null],[7,10,3,7,0,0,1,1,1,1],[8,10,2,3,5,0,0.375,1,0,0],[9,10,0,10,0,0,1,1,1,1],[10,10,0,10,0,0,1,1,0,0],[11,10,0,10,0,0,1,1,1,1],[12,10,0,10,0,0,1,1,0,0],[13,10,4,6,0,0,1,1,1,1],[14,10,0,10,0,3,1,1,1,1],[15,10,0,10,0,10,1,1,1,1],[16,10,0,0,10,0,0,0,0,null],[17,10,0,10,0,0,1,0,0,null],[18,10,0,4,6,0,0.4,1,0,0],[19,10,0,10,0,0,1,1,1,1],[20,10,0,10,0,0,1,1,1,1]]', '$[*]' COLUMNS (idx NUMBER PATH '$[0]', OrderedQuantity NUMBER PATH '$[1]', CancelledQuantity NUMBER PATH '$[2]', ShippedQuantity NUMBER PATH '$[3]', OpenQuantity NUMBER PATH '$[4]', ReturnedQuantity NUMBER PATH '$[5]', FillRate NUMBER PATH '$[6]', EligibleOrders NUMBER PATH '$[7]', OTIFOrders NUMBER PATH '$[8]', OTIFRate NUMBER PATH '$[9]'))),
scales AS (SELECT LEVEL AS scale_n FROM dual CONNECT BY LEVEL <= 10),
orders AS (SELECT 'ORD-'||LPAD((scale_n-1)*20+idx,4,'0') OrderID, idx, scale_n, scenario, DATE '2026-12-20'-10-scale_n OrderDate, DATE '2026-12-20'+due_offset PromisedDate FROM scenario_seed CROSS JOIN scales),
order_lines AS (SELECT o.OrderID, o.OrderID||'-'||LPAD(l.j,2,'0') LineID, l.qty*o.scale_n OrderedQty, l.cancel_qty*o.scale_n CancelledQty, CASE WHEN l.cancel_qty>0 THEN o.OrderDate+1 END CancellationDate FROM orders o JOIN line_seed l ON o.idx=l.idx),
shipments AS (SELECT o.OrderID||'-'||LPAD(s.j,2,'0') LineID, o.PromisedDate+s.day_offset DeliveredDate,s.qty*o.scale_n Quantity FROM orders o JOIN ship_seed s ON o.idx=s.idx),
returns AS (SELECT o.OrderID||'-'||LPAD(r.j,2,'0') LineID, o.PromisedDate+r.day_offset ReturnDate,r.qty*o.scale_n Quantity FROM orders o JOIN return_seed r ON o.idx=r.idx),
expected AS (SELECT o.OrderID, e.OrderedQuantity*o.scale_n OrderedQuantity, e.CancelledQuantity*o.scale_n CancelledQuantity, e.ShippedQuantity*o.scale_n ShippedQuantity, e.OpenQuantity*o.scale_n OpenQuantity, e.ReturnedQuantity*o.scale_n ReturnedQuantity, e.FillRate FillRate, e.EligibleOrders EligibleOrders, e.OTIFOrders OTIFOrders, e.OTIFRate OTIFRate FROM orders o JOIN expected_seed e ON e.idx=o.idx),
shipment_totals AS (SELECT s.LineID, SUM(CASE WHEN s.DeliveredDate<=DATE '2026-12-20' THEN s.Quantity ELSE 0 END) shipped,SUM(CASE WHEN s.DeliveredDate<=DATE '2026-12-20' AND s.DeliveredDate<=o.PromisedDate THEN s.Quantity ELSE 0 END) on_time FROM shipments s JOIN order_lines l ON l.LineID=s.LineID JOIN orders o ON o.OrderID=l.OrderID GROUP BY s.LineID),
return_totals AS (SELECT LineID,SUM(Quantity) returned FROM returns WHERE ReturnDate<=DATE '2026-12-20' GROUP BY LineID),
line_metrics AS (SELECT l.OrderID,l.OrderedQty ordered,CASE WHEN l.CancellationDate<=DATE '2026-12-20' THEN l.CancelledQty ELSE 0 END cancelled,COALESCE(s.shipped,0) shipped,COALESCE(s.on_time,0) on_time,COALESCE(r.returned,0) returned FROM order_lines l LEFT JOIN shipment_totals s ON s.LineID=l.LineID LEFT JOIN return_totals r ON r.LineID=l.LineID),
order_metrics AS (SELECT o.OrderID,o.Scenario,o.PromisedDate,SUM(l.ordered) OrderedQuantity,SUM(l.cancelled) CancelledQuantity,SUM(l.shipped) ShippedQuantity,SUM(GREATEST(l.ordered-l.cancelled-l.shipped,0)) OpenQuantity,SUM(l.returned) ReturnedQuantity,MIN(CASE WHEN l.on_time>=l.ordered-l.cancelled THEN 1 ELSE 0 END) all_lines_otif FROM orders o JOIN line_metrics l ON l.OrderID=o.OrderID GROUP BY o.OrderID,o.Scenario,o.PromisedDate),
scored AS (SELECT om.*,CASE WHEN PromisedDate<=DATE '2026-12-20' AND OrderedQuantity>CancelledQuantity THEN 1 ELSE 0 END EligibleOrders FROM order_metrics om),
actual AS (SELECT OrderID,Scenario,OrderedQuantity,CancelledQuantity,ShippedQuantity,OpenQuantity,ReturnedQuantity,ShippedQuantity/NULLIF(OrderedQuantity-CancelledQuantity,0) FillRate,EligibleOrders,EligibleOrders*all_lines_otif OTIFOrders,CASE WHEN EligibleOrders=1 THEN all_lines_otif END OTIFRate FROM scored),
comparisons AS (SELECT a.OrderID,'OrderedQuantity' Metric,a.OrderedQuantity ActualValue,e.OrderedQuantity ExpectedValue FROM actual a JOIN expected e ON a.OrderID=e.OrderID
UNION ALL
SELECT a.OrderID,'CancelledQuantity' Metric,a.CancelledQuantity ActualValue,e.CancelledQuantity ExpectedValue FROM actual a JOIN expected e ON a.OrderID=e.OrderID
UNION ALL
SELECT a.OrderID,'ShippedQuantity' Metric,a.ShippedQuantity ActualValue,e.ShippedQuantity ExpectedValue FROM actual a JOIN expected e ON a.OrderID=e.OrderID
UNION ALL
SELECT a.OrderID,'OpenQuantity' Metric,a.OpenQuantity ActualValue,e.OpenQuantity ExpectedValue FROM actual a JOIN expected e ON a.OrderID=e.OrderID
UNION ALL
SELECT a.OrderID,'ReturnedQuantity' Metric,a.ReturnedQuantity ActualValue,e.ReturnedQuantity ExpectedValue FROM actual a JOIN expected e ON a.OrderID=e.OrderID
UNION ALL
SELECT a.OrderID,'FillRate' Metric,a.FillRate ActualValue,e.FillRate ExpectedValue FROM actual a JOIN expected e ON a.OrderID=e.OrderID
UNION ALL
SELECT a.OrderID,'EligibleOrders' Metric,a.EligibleOrders ActualValue,e.EligibleOrders ExpectedValue FROM actual a JOIN expected e ON a.OrderID=e.OrderID
UNION ALL
SELECT a.OrderID,'OTIFOrders' Metric,a.OTIFOrders ActualValue,e.OTIFOrders ExpectedValue FROM actual a JOIN expected e ON a.OrderID=e.OrderID
UNION ALL
SELECT a.OrderID,'OTIFRate' Metric,a.OTIFRate ActualValue,e.OTIFRate ExpectedValue FROM actual a JOIN expected e ON a.OrderID=e.OrderID),
checks AS (SELECT c.*,CASE WHEN ActualValue IS NULL AND ExpectedValue IS NULL THEN 1 WHEN ActualValue IS NULL OR ExpectedValue IS NULL THEN 0 WHEN ABS(ActualValue-ExpectedValue)<=0.00000001 THEN 1 ELSE 0 END passed FROM comparisons c)
SELECT COUNT(DISTINCT OrderID) AS orders_checked, COUNT(*) AS total_checks,SUM(passed) AS passed_checks,COUNT(*)-SUM(passed) AS failed_checks,ROUND(100*AVG(passed),2) AS pass_pct FROM checks;

-- To export full per-order results, replace final SELECT with:
-- SELECT * FROM actual ORDER BY OrderID;
