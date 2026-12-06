let
    Dossier = Excel.CurrentWorkbook(){[Name="pDossier"]}[Content]{0}[Column1],
    Fin = Date.From(Excel.CurrentWorkbook(){[Name="pFin"]}[Content]{0}[Column1]),
    Societes = Excel.CurrentWorkbook(){[Name="tSocietes"]}[Content],
    Fichiers = Table.SelectRows(Folder.Files(Dossier), each Text.Contains([Name], "FEC") and [Extension] = ".txt"),
    Lus = Table.AddColumn(Fichiers, "Lignes", each Table.PromoteHeaders(
        Csv.Document([Content], [Delimiter = "|", Encoding = 65001, QuoteStyle = QuoteStyle.None]), [PromoteAllScalars = true])),
    AvecSiren = Table.AddColumn(Lus, "siren", each Text.Start([Name], 9)),
    Joint = Table.NestedJoin(AvecSiren, {"siren"}, Societes, {"siren"}, "S", JoinKind.Inner),
    Code = Table.ExpandTableColumn(Joint, "S", {"code"}, {"Societe"}),
    Deplie = Table.ExpandTableColumn(Table.SelectColumns(Code, {"Societe", "Lignes"}), "Lignes",
        {"EcritureDate", "CompteNum", "CompAuxNum", "Debit", "Credit"}),
    Types = Table.TransformColumns(Deplie, {
        {"Debit", each Number.From(_, "fr-FR"), type number},
        {"Credit", each Number.From(_, "fr-FR"), type number},
        {"EcritureDate", each #date(Number.From(Text.Start(_, 4)), Number.From(Text.Middle(_, 4, 2)), Number.From(Text.End(_, 2))), type date}}),
    Periode = Table.SelectRows(Types, each [EcritureDate] <= Fin),
    Solde = Table.AddColumn(Periode, "Solde", each [Debit] - [Credit], type number)
in
    Solde
