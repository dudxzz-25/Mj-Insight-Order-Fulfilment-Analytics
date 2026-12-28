-- Run after the Power BI Desktop refresh. Use the actual observed refresh time and connector-generated statement.
-- Manual SQL from the native source lab is NOT evidence of folding.
SELECT statement_id, start_time, end_time, statement_text, client_application, execution_status
FROM system.query.history
WHERE start_time >= current_timestamp() - INTERVAL 1 DAY
  AND lower(statement_text) LIKE '%mj_phase2_sales_clean%'
ORDER BY start_time DESC LIMIT 100;
