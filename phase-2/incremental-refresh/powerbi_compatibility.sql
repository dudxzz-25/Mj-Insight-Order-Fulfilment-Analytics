-- Synthetic fixture only; create a separate compatibility view, never replace the Delta table.
CREATE VIEW IF NOT EXISTS workspace.default.mj_phase2_sales_powerbi AS
SELECT VendaID, PedidoID, CAST(Data AS TIMESTAMP) AS Data, ClienteID, ProdutoID, LojaID, CanalID, Quantidade, PrecoUnitario, CustoUnitario, Desconto
FROM workspace.default.mj_phase2_sales_clean;
SELECT typeof(Data) AS data_type, COUNT(*) AS rows_total,
COUNT_IF(Data >= TIMESTAMP '2025-01-01 00:00:00' AND Data < TIMESTAMP '2025-02-01 00:00:00') AS january_rows,
SUM(Quantidade*PrecoUnitario*(1-Desconto)) AS revenue
FROM workspace.default.mj_phase2_sales_powerbi GROUP BY typeof(Data);
