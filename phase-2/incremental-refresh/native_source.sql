-- Native SQL Warehouse run, 2026-12-28. Initial staging table created by CSV upload.
SET TIME ZONE 'UTC';
CREATE TABLE workspace.default.mj_phase2_sales_clean USING DELTA AS
SELECT CAST(VendaID AS BIGINT) VendaID, PedidoID, CAST(Data AS TIMESTAMP_NTZ) Data,
CAST(ClienteID AS BIGINT) ClienteID, CAST(ProdutoID AS BIGINT) ProdutoID,
CAST(LojaID AS BIGINT) LojaID, CAST(CanalID AS BIGINT) CanalID, CAST(Quantidade AS BIGINT) Quantidade,
CAST(PrecoUnitario AS DECIMAL(18,4)) PrecoUnitario, CAST(CustoUnitario AS DECIMAL(18,4)) CustoUnitario,
CAST(Desconto AS DECIMAL(18,4)) Desconto FROM workspace.default.mj_phase2_sales_stage;
SELECT COUNT(*) AS sales_rows, COUNT(DISTINCT VendaID) AS unique_ids, MIN(Data) AS min_date, MAX(Data) AS max_date,
SUM(Quantidade*PrecoUnitario*(1-Desconto)) AS revenue,
COUNT_IF(Data IS NULL OR VendaID IS NULL OR Quantidade IS NULL OR PrecoUnitario IS NULL OR Desconto IS NULL) AS nulls,
COUNT_IF(Data >= TIMESTAMP_NTZ '2025-01-01 00:00:00' AND Data < TIMESTAMP_NTZ '2025-02-01 00:00:00') AS jan_2025_rows
FROM workspace.default.mj_phase2_sales_clean;
-- Separately executed and saved as monthly reconciliation query.
SELECT LojaID, date_format(Data,'yyyy-MM') AS AnoMes, COUNT(*) AS SalesRows,
SUM(Quantidade*PrecoUnitario*(1-Desconto)) AS Revenue,
SUM(Quantidade*PrecoUnitario*(1-Desconto)-Quantidade*CustoUnitario) AS Profit
FROM workspace.default.mj_phase2_sales_clean
WHERE Data >= TIMESTAMP_NTZ '2024-01-01 00:00:00' AND Data < TIMESTAMP_NTZ '2026-01-01 00:00:00'
GROUP BY LojaID, date_format(Data,'yyyy-MM') ORDER BY AnoMes, LojaID;
