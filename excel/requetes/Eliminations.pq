let
    Lignes = Table.SelectRows(Balance, each [Paire] <> null),
    Tri = Table.Sort(Lignes, {{"Paire", Order.Ascending}, {"Societe", Order.Ascending}})
in
    Tri
