let
    Source = DatabricksMultiCloud.Catalogs(pDatabricksHost, pDatabricksHttpPath, [Catalog=null, Database=null, EnableAutomaticProxyDiscovery=null]),
    Catalog = Source{[Name=pCatalog, Kind="Database"]}[Data],
    Schema = Catalog{[Name=pSchema, Kind="Schema"]}[Data],
    Sales = Schema{[Name="mj_phase2_sales_clean", Kind="Table"]}[Data],
    Filtered = Table.SelectRows(Sales, each [Data] >= RangeStart and [Data] < RangeEnd)
in
    Filtered
