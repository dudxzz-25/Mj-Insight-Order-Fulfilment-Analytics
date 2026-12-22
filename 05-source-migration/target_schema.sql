PRAGMA foreign_keys=ON;
CREATE TABLE sales_header(order_no TEXT PRIMARY KEY, case_code TEXT NOT NULL, booked_day INTEGER NOT NULL, due_day INTEGER NOT NULL, account_no TEXT NOT NULL);
CREATE TABLE sales_item(item_no TEXT PRIMARY KEY, order_no TEXT NOT NULL REFERENCES sales_header(order_no), product_no TEXT NOT NULL, requested_qty INTEGER NOT NULL, void_qty INTEGER, void_day INTEGER);
CREATE TABLE delivery(event_no TEXT PRIMARY KEY, item_no TEXT NOT NULL REFERENCES sales_item(item_no), received_day INTEGER NOT NULL, received_qty INTEGER NOT NULL);
CREATE TABLE return_event(event_no TEXT PRIMARY KEY, item_no TEXT NOT NULL REFERENCES sales_item(item_no), received_day INTEGER NOT NULL, received_qty INTEGER NOT NULL);
