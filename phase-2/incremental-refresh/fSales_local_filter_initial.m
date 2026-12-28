let
    Source = DatabricksMultiCloud.Catalogs(pDatabricksHost, pDatabricksHttpPath, [Catalog=null, Database=null, EnableAutomaticProxyDiscovery=null]),
    Catalog = Source{[Name=pCatalog, Kind="Database"]}[Data],
    Schema = Catalog{[Name=pSchema, Kind="Schema"]}[Data],
    Sales = Schema{[Name="mj_phase2_sales_clean", Kind="Table"]}[Data],
    Typed = Table.TransformColumnTypes(Sales, {{"Data", type datetime}}, "pt-BR"),
    Filtered = Table.SelectRows(Typed, each [Data] >= RangeStart and [Data] < RangeEnd)
in
    Filtered
