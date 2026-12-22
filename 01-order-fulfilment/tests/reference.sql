-- Independent SQLite reconciliation query.
-- The bind variable :as_of is the snapshot date (ISO 8601).
WITH shipment_totals AS (
    SELECT s.LineID,
           SUM(CASE WHEN s.DeliveredDate <= :as_of THEN s.Quantity ELSE 0 END) AS shipped,
           SUM(CASE WHEN s.DeliveredDate <= :as_of AND s.DeliveredDate <= o.PromisedDate
                    THEN s.Quantity ELSE 0 END) AS on_time
    FROM Shipments s
    JOIN OrderLines l ON l.LineID = s.LineID
    JOIN Orders o ON o.OrderID = l.OrderID
    GROUP BY s.LineID
), return_totals AS (
    SELECT LineID, SUM(Quantity) AS returned
    FROM Returns WHERE ReturnDate <= :as_of GROUP BY LineID
), line_metrics AS (
    SELECT l.OrderID, l.OrderedQty AS ordered,
           CASE WHEN l.CancellationDate <= :as_of THEN l.CancelledQty ELSE 0 END AS cancelled,
           COALESCE(s.shipped,0) AS shipped, COALESCE(s.on_time,0) AS on_time,
           COALESCE(r.returned,0) AS returned
    FROM OrderLines l LEFT JOIN shipment_totals s ON s.LineID=l.LineID
    LEFT JOIN return_totals r ON r.LineID=l.LineID
), order_metrics AS (
    SELECT o.OrderID, o.Scenario, o.PromisedDate,
           SUM(l.ordered) AS OrderedQuantity, SUM(l.cancelled) AS CancelledQuantity,
           SUM(l.shipped) AS ShippedQuantity,
           SUM(MAX(l.ordered-l.cancelled-l.shipped,0)) AS OpenQuantity,
           SUM(l.returned) AS ReturnedQuantity,
           MIN(CASE WHEN l.on_time >= l.ordered-l.cancelled THEN 1 ELSE 0 END) AS all_lines_otif
    FROM Orders o JOIN line_metrics l ON l.OrderID=o.OrderID
    GROUP BY o.OrderID, o.Scenario, o.PromisedDate
), scored AS (
    SELECT *,
           CASE WHEN PromisedDate <= :as_of AND OrderedQuantity > CancelledQuantity THEN 1 ELSE 0 END AS EligibleOrders
    FROM order_metrics
)
SELECT OrderID, Scenario, OrderedQuantity, CancelledQuantity, ShippedQuantity, OpenQuantity,
       ReturnedQuantity,
       1.0*ShippedQuantity/NULLIF(OrderedQuantity-CancelledQuantity,0) AS FillRate,
       EligibleOrders, EligibleOrders*all_lines_otif AS OTIFOrders,
       CASE WHEN EligibleOrders=1 THEN all_lines_otif END AS OTIFRate
FROM scored ORDER BY OrderID;
