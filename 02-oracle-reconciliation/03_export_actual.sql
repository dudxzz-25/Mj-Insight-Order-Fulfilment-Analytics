SELECT OrderID AS "OrderID",
       Scenario AS "Scenario",
       OrderedQuantity AS "OrderedQuantity",
       CancelledQuantity AS "CancelledQuantity",
       ShippedQuantity AS "ShippedQuantity",
       OpenQuantity AS "OpenQuantity",
       ReturnedQuantity AS "ReturnedQuantity",
       FillRate AS "FillRate",
       EligibleOrders AS "EligibleOrders",
       OTIFOrders AS "OTIFOrders",
       OTIFRate AS "OTIFRate"
FROM MJ_UAT_ACTUAL ORDER BY OrderID;
