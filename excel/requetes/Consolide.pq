let
    HorsGroupe = Table.SelectRows(Balance, each [Paire] = null),
    Plan = Excel.CurrentWorkbook(){[Name="tPlan"]}[Content],
    Joint = Table.NestedJoin(HorsGroupe, {"CompteNum"}, Plan, {"compte"}, "P", JoinKind.LeftOuter),
    Rubrique = Table.ExpandTableColumn(Joint, "P", {"rubrique"}, {"Rubrique"}),
    Groupe = Table.Group(Rubrique, {"Rubrique"}, {
        {"Mois", each Number.Round(List.Sum([Mois]), 2), type number},
        {"Cumul", each Number.Round(List.Sum([Cumul]), 2), type number}})
in
    Groupe
