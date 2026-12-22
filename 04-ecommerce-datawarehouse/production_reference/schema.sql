PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS etl_checkpoint (
  stream TEXT PRIMARY KEY,
  last_seq INTEGER NOT NULL CHECK(last_seq>=0)
);
INSERT OR IGNORE INTO etl_checkpoint VALUES ('sales_cdc',0);
CREATE TABLE IF NOT EXISTS etl_event (
  seq INTEGER PRIMARY KEY CHECK(seq>0),
  payload_hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS etl_batch (
  batch_id INTEGER PRIMARY KEY,
  first_seq INTEGER NOT NULL,
  last_seq INTEGER NOT NULL,
  events_applied INTEGER NOT NULL,
  facts_before INTEGER NOT NULL,
  facts_after INTEGER NOT NULL,
  net_cents_before INTEGER NOT NULL,
  net_cents_after INTEGER NOT NULL,
  committed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS customer_assertion (
  customer_id INTEGER NOT NULL,
  effective_from TEXT NOT NULL,
  customer_name TEXT NOT NULL,
  state TEXT NOT NULL,
  source_seq INTEGER NOT NULL,
  PRIMARY KEY(customer_id,effective_from)
);
CREATE TABLE IF NOT EXISTS dim_customer (
  customer_key INTEGER PRIMARY KEY AUTOINCREMENT,
  customer_id INTEGER NOT NULL,
  customer_name TEXT NOT NULL,
  state TEXT NOT NULL,
  effective_from TEXT NOT NULL,
  effective_to TEXT,
  source_seq INTEGER NOT NULL,
  UNIQUE(customer_id,effective_from),
  CHECK(effective_to IS NULL OR effective_to>effective_from)
);
CREATE UNIQUE INDEX IF NOT EXISTS one_current_customer
  ON dim_customer(customer_id) WHERE effective_to IS NULL;
CREATE TABLE IF NOT EXISTS dim_product (
  product_key INTEGER PRIMARY KEY,
  product_id INTEGER NOT NULL UNIQUE,
  product_name TEXT NOT NULL,
  category TEXT NOT NULL,
  source_seq INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS dim_date (
  date_key INTEGER PRIMARY KEY,
  full_date TEXT NOT NULL UNIQUE,
  year INTEGER NOT NULL,
  quarter INTEGER NOT NULL,
  month INTEGER NOT NULL,
  month_name TEXT NOT NULL,
  day INTEGER NOT NULL,
  weekday INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS dim_channel (
  channel_key INTEGER PRIMARY KEY,
  channel TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS fact_sales (
  sale_key INTEGER PRIMARY KEY,
  sale_id INTEGER NOT NULL UNIQUE,
  customer_key INTEGER NOT NULL REFERENCES dim_customer(customer_key),
  product_key INTEGER NOT NULL REFERENCES dim_product(product_key),
  date_key INTEGER NOT NULL REFERENCES dim_date(date_key),
  channel_key INTEGER NOT NULL REFERENCES dim_channel(channel_key),
  quantity INTEGER NOT NULL CHECK(quantity>0),
  unit_price_cents INTEGER NOT NULL CHECK(unit_price_cents>=0),
  discount_bps INTEGER NOT NULL CHECK(discount_bps BETWEEN 0 AND 10000),
  gross_cents INTEGER NOT NULL CHECK(gross_cents>=0),
  net_cents INTEGER NOT NULL CHECK(net_cents BETWEEN 0 AND gross_cents),
  is_deleted INTEGER NOT NULL DEFAULT 0 CHECK(is_deleted IN(0,1)),
  source_seq INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_fact_date ON fact_sales(date_key);
CREATE INDEX IF NOT EXISTS idx_fact_product ON fact_sales(product_key);
CREATE INDEX IF NOT EXISTS idx_fact_customer ON fact_sales(customer_key);
CREATE INDEX IF NOT EXISTS idx_fact_channel ON fact_sales(channel_key);
CREATE VIEW IF NOT EXISTS active_sales AS SELECT * FROM fact_sales WHERE is_deleted=0;

CREATE VIEW IF NOT EXISTS fact_sales_analytics AS
SELECT sale_key,sale_id,customer_key,product_key,date_key,channel_key,quantity,
       unit_price_cents/100.0 AS unit_price,discount_bps/10000.0 AS discount_pct,
       gross_cents/100.0 AS gross_amount,net_cents/100.0 AS net_amount
FROM active_sales;
CREATE VIEW IF NOT EXISTS customer_current AS SELECT * FROM dim_customer
WHERE effective_from<=date('now') AND (effective_to IS NULL OR effective_to>date('now'));
