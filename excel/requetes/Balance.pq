let
    Fin = Date.From(Excel.CurrentWorkbook(){[Name="pFin"]}[Content]{0}[Column1]),
    Debut = Date.StartOfMonth(Fin),
    AvecTiers = Table.AddColumn(FEC, "Aux", each if List.Contains({"411000", "401000"}, [CompteNum]) then [CompAuxNum] else "", type text),
    Groupe = Table.Group(AvecTiers, {"Societe", "CompteNum", "Aux"}, {
        {"Cumul", each Number.Round(List.Sum([Solde]), 2), type number},
        {"Mois", each Number.Round(List.Sum(List.Combine({{0}, Table.SelectRows(_, (r) => r[EcritureDate] >= Debut)[Solde]})), 2), type number}}),
    Elim = Excel.CurrentWorkbook(){[Name="tElim"]}[Content],
    Joint = Table.NestedJoin(Groupe, {"Societe", "CompteNum", "Aux"}, Table.TransformColumnTypes(Elim, {{"aux", type text}}),
        {"societe", "compte", "aux"}, "E", JoinKind.LeftOuter),
    Paire = Table.ExpandTableColumn(Joint, "E", {"paire"}, {"Paire"})
in
    Paire
