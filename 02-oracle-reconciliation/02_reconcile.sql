CREATE VIEW MJ_UAT_ACTUAL AS
-- Oracle adaptation of the independent SQL reference.
-- Fixed snapshot DATE '2026-12-20' is the snapshot date (ISO 8601).
WITH shipment_totals AS (
    SELECT s.LineID,
           SUM(CASE WHEN s.DeliveredDate <= DATE '2026-12-20' THEN s.Quantity ELSE 0 END) AS shipped,
           SUM(CASE WHEN s.DeliveredDate <= DATE '2026-12-20' AND s.DeliveredDate <= o.PromisedDate
                    THEN s.Quantity ELSE 0 END) AS on_time
    FROM MJ_UAT_SHIPMENTS s
    JOIN MJ_UAT_LINES l ON l.LineID = s.LineID
    JOIN MJ_UAT_ORDERS o ON o.OrderID = l.OrderID
    GROUP BY s.LineID
), return_totals AS (
    SELECT LineID, SUM(Quantity) AS returned
    FROM MJ_UAT_RETURNS WHERE ReturnDate <= DATE '2026-12-20' GROUP BY LineID
), line_metrics AS (
    SELECT l.OrderID, l.OrderedQty AS ordered,
           CASE WHEN l.CancellationDate <= DATE '2026-12-20' THEN l.CancelledQty ELSE 0 END AS cancelled,
           COALESCE(s.shipped,0) AS shipped, COALESCE(s.on_time,0) AS on_time,
           COALESCE(r.returned,0) AS returned
    FROM MJ_UAT_LINES l LEFT JOIN shipment_totals s ON s.LineID=l.LineID
    LEFT JOIN return_totals r ON r.LineID=l.LineID
), order_metrics AS (
    SELECT o.OrderID, o.Scenario, o.PromisedDate,
           SUM(l.ordered) AS OrderedQuantity, SUM(l.cancelled) AS CancelledQuantity,
           SUM(l.shipped) AS ShippedQuantity,
           SUM(GREATEST(l.ordered-l.cancelled-l.shipped,0)) AS OpenQuantity,
           SUM(l.returned) AS ReturnedQuantity,
           MIN(CASE WHEN l.on_time >= l.ordered-l.cancelled THEN 1 ELSE 0 END) AS all_lines_otif
    FROM MJ_UAT_ORDERS o JOIN line_metrics l ON l.OrderID=o.OrderID
    GROUP BY o.OrderID, o.Scenario, o.PromisedDate
), scored AS (
    SELECT om.*,
           CASE WHEN PromisedDate <= DATE '2026-12-20' AND OrderedQuantity > CancelledQuantity THEN 1 ELSE 0 END AS EligibleOrders
    FROM order_metrics om
)
SELECT OrderID, Scenario, OrderedQuantity, CancelledQuantity, ShippedQuantity, OpenQuantity,
       ReturnedQuantity,
       1.0*ShippedQuantity/NULLIF(OrderedQuantity-CancelledQuantity,0) AS FillRate,
       EligibleOrders, EligibleOrders*all_lines_otif AS OTIFOrders,
       CASE WHEN EligibleOrders=1 THEN all_lines_otif END AS OTIFRate
FROM scored;

CREATE VIEW MJ_UAT_CHECKS AS
WITH comparisons AS (
SELECT a.OrderID, 'OrderedQuantity' AS Metric, a.OrderedQuantity AS ActualValue, e.OrderedQuantity AS ExpectedValue FROM MJ_UAT_ACTUAL a JOIN MJ_UAT_EXPECTED e ON e.OrderID=a.OrderID
UNION ALL
SELECT a.OrderID, 'CancelledQuantity' AS Metric, a.CancelledQuantity AS ActualValue, e.CancelledQuantity AS ExpectedValue FROM MJ_UAT_ACTUAL a JOIN MJ_UAT_EXPECTED e ON e.OrderID=a.OrderID
UNION ALL
SELECT a.OrderID, 'ShippedQuantity' AS Metric, a.ShippedQuantity AS ActualValue, e.ShippedQuantity AS ExpectedValue FROM MJ_UAT_ACTUAL a JOIN MJ_UAT_EXPECTED e ON e.OrderID=a.OrderID
UNION ALL
SELECT a.OrderID, 'OpenQuantity' AS Metric, a.OpenQuantity AS ActualValue, e.OpenQuantity AS ExpectedValue FROM MJ_UAT_ACTUAL a JOIN MJ_UAT_EXPECTED e ON e.OrderID=a.OrderID
UNION ALL
SELECT a.OrderID, 'ReturnedQuantity' AS Metric, a.ReturnedQuantity AS ActualValue, e.ReturnedQuantity AS ExpectedValue FROM MJ_UAT_ACTUAL a JOIN MJ_UAT_EXPECTED e ON e.OrderID=a.OrderID
UNION ALL
SELECT a.OrderID, 'FillRate' AS Metric, a.FillRate AS ActualValue, e.FillRate AS ExpectedValue FROM MJ_UAT_ACTUAL a JOIN MJ_UAT_EXPECTED e ON e.OrderID=a.OrderID
UNION ALL
SELECT a.OrderID, 'EligibleOrders' AS Metric, a.EligibleOrders AS ActualValue, e.EligibleOrders AS ExpectedValue FROM MJ_UAT_ACTUAL a JOIN MJ_UAT_EXPECTED e ON e.OrderID=a.OrderID
UNION ALL
SELECT a.OrderID, 'OTIFOrders' AS Metric, a.OTIFOrders AS ActualValue, e.OTIFOrders AS ExpectedValue FROM MJ_UAT_ACTUAL a JOIN MJ_UAT_EXPECTED e ON e.OrderID=a.OrderID
UNION ALL
SELECT a.OrderID, 'OTIFRate' AS Metric, a.OTIFRate AS ActualValue, e.OTIFRate AS ExpectedValue FROM MJ_UAT_ACTUAL a JOIN MJ_UAT_EXPECTED e ON e.OrderID=a.OrderID
)
SELECT c.*, CASE
  WHEN ActualValue IS NULL AND ExpectedValue IS NULL THEN 'PASS'
  WHEN ActualValue IS NULL OR ExpectedValue IS NULL THEN 'FAIL'
  WHEN ABS(ActualValue-ExpectedValue) <= 0.00000001 THEN 'PASS'
  ELSE 'FAIL' END AS Status
FROM comparisons c;

-- Coverage: all four values must be 200. This detects missing orders, not just metric mismatches.
SELECT (SELECT COUNT(*) FROM MJ_UAT_ORDERS) AS SourceOrders,
       (SELECT COUNT(*) FROM MJ_UAT_EXPECTED) AS ExpectedOrders,
       (SELECT COUNT(*) FROM MJ_UAT_ACTUAL) AS ActualOrders,
       (SELECT COUNT(*) FROM MJ_UAT_ACTUAL a JOIN MJ_UAT_EXPECTED e ON a.OrderID=e.OrderID) AS MatchedOrders
FROM DUAL;
-- Expected 1800 total, 1800 passed, 0 failed.
SELECT COUNT(*) AS TotalChecks,
       SUM(CASE WHEN Status='PASS' THEN 1 ELSE 0 END) AS PassedChecks,
       SUM(CASE WHEN Status='FAIL' THEN 1 ELSE 0 END) AS FailedChecks
FROM MJ_UAT_CHECKS;
-- Expected no rows. Inspect mismatches instead of overriding metrics.
SELECT * FROM MJ_UAT_CHECKS WHERE Status='FAIL' ORDER BY OrderID, Metric;
-- Compare aggregate rates using ratio of sums, not average of order percentages.
SELECT SUM(OrderedQuantity) OrderedUnits, SUM(CancelledQuantity) CancelledUnits,
       SUM(ShippedQuantity) DeliveredUnits, SUM(OpenQuantity) OpenUnits,
       SUM(ReturnedQuantity) ReturnedUnits,
       SUM(ShippedQuantity)/NULLIF(SUM(OrderedQuantity-CancelledQuantity),0) FillRate,
       SUM(OTIFOrders)/NULLIF(SUM(EligibleOrders),0) OTIFRate
FROM MJ_UAT_ACTUAL;
