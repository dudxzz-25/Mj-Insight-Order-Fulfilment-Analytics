# Databricks notebook source
# Run in personal, authorized sandbox using the clean synthetic CSV.
# Set csv_path to the uploaded CSV within a Unity Catalog volume.
# Do not touch other existing tables. A dedicated table is reserved for this lab.
dbutils.widgets.text("csv_path", "/Volumes/workspace/default/your_volume/mj_phase2_sales_clean.csv")
dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema", "default")
import re
from pyspark.sql import functions as F
catalog, schema = [dbutils.widgets.get(x) for x in ("catalog", "schema")]
assert all(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", x) for x in (catalog, schema)), "Invalid Unity Catalog identifier"
name = f"`{catalog}`.`{schema}`.`mj_phase2_sales_clean`"
raw = spark.read.option("header", True).option("mode", "FAILFAST").csv(dbutils.widgets.get("csv_path"))
sales = raw.select(
    F.col("VendaID").cast("long").alias("VendaID"), F.col("PedidoID"),
    F.col("Data").cast("timestamp_ntz").alias("Data"),
    *[F.col(x).cast("long").alias(x) for x in ["ClienteID","ProdutoID","LojaID","CanalID","Quantidade"]],
    *[F.col(x).cast("decimal(18,4)").alias(x) for x in ["PrecoUnitario","CustoUnitario","Desconto"]])
assert sales.count() == sales.select("VendaID").distinct().count() == 15485
assert sales.filter("VendaID IS NULL OR Data IS NULL OR PedidoID IS NULL OR ClienteID IS NULL OR ProdutoID IS NULL OR LojaID IS NULL OR CanalID IS NULL OR Quantidade IS NULL OR PrecoUnitario IS NULL OR CustoUnitario IS NULL OR Desconto IS NULL").count() == 0
# Fail rather than overwrite a previously existing table.
sales.write.format("delta").mode("errorifexists").saveAsTable(name)
display(spark.sql(f"SELECT count(*) AS rows, count(distinct VendaID) AS ids, sum(Quantidade*PrecoUnitario*(1-Desconto)) AS revenue FROM {name}"))
