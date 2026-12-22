-- SQLite adapter demonstration. Use native dates and governed keys in real ERP views.
CREATE VIEW Orders AS
SELECT substr(order_no,5) AS OrderID, case_code AS Scenario,
       printf('%04d-%02d-%02d',booked_day/10000,booked_day/100%100,booked_day%100) AS OrderDate,
       printf('%04d-%02d-%02d',due_day/10000,due_day/100%100,due_day%100) AS PromisedDate,
       substr(account_no,5) AS CustomerID FROM sales_header;
CREATE VIEW OrderLines AS
SELECT substr(item_no,5) AS LineID, substr(order_no,5) AS OrderID, substr(product_no,5) AS SKU,
       requested_qty AS OrderedQty, coalesce(void_qty,0) AS CancelledQty,
       CASE WHEN void_day IS NOT NULL THEN printf('%04d-%02d-%02d',void_day/10000,void_day/100%100,void_day%100) END AS CancellationDate FROM sales_item;
CREATE VIEW Shipments AS
SELECT substr(event_no,5) AS ShipmentID, substr(item_no,5) AS LineID,
       printf('%04d-%02d-%02d',received_day/10000,received_day/100%100,received_day%100) AS DeliveredDate,
       received_qty AS Quantity FROM delivery;
CREATE VIEW Returns AS
SELECT substr(event_no,5) AS ReturnID, substr(item_no,5) AS LineID,
       printf('%04d-%02d-%02d',received_day/10000,received_day/100%100,received_day%100) AS ReturnDate,
       received_qty AS Quantity FROM return_event;
