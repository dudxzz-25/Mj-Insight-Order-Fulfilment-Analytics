let
    MinDate = #date(2024, 1, 1),
    MaxDate = #date(2025, 12, 31),
    DateList = List.Dates(MinDate, Duration.Days(MaxDate - MinDate) + 1, #duration(1,0,0,0)),
    Source = Table.FromList(DateList, Splitter.SplitByNothing(), {"Date"}),
    AddedAno = Table.AddColumn(Source, "Ano", each Date.Year([Date]), Int64.Type),
    AddedMesNumero = Table.AddColumn(AddedAno, "MesNumero", each Date.Month([Date]), Int64.Type),
    AddedMes = Table.AddColumn(AddedMesNumero, "Mes", each Date.ToText([Date], "MMM", "en-US"), type text),
    AddedAnoMes = Table.AddColumn(AddedMes, "AnoMes", each Text.From(Date.Year([Date])) & "-" & Text.PadStart(Text.From(Date.Month([Date])), 2, "0"), type text),
    AddedTrimestre = Table.AddColumn(AddedAnoMes, "Trimestre", each "Q" & Text.From(Date.QuarterOfYear([Date])), type text),
    AddedDiaSemanaNumero = Table.AddColumn(AddedTrimestre, "DiaSemanaNumero", each Date.DayOfWeek([Date]) + 1, Int64.Type),
    AddedDiaSemana = Table.AddColumn(AddedDiaSemanaNumero, "DiaSemana", each Date.ToText([Date], "dddd", "en-US"), type text),
    ChangedType = Table.TransformColumnTypes(AddedDiaSemana, {{"Date", type date}})
in
    ChangedType
