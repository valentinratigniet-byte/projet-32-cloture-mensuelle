"""Construit le classeur de consolidation (excel/consolidation.xlsx) : référentiels en tableaux Excel, paramètres nommés
et 4 requêtes Power Query, lisibles et modifiables par un contrôleur dans Données > Requêtes et connexions.
- FEC        : lit les FEC du dossier de dépôt (un fichier par société), jusqu'à la fin de la période ;
- Balance    : soldes par société, compte (et tiers pour 411/401), cumul de l'exercice et mois ;
- Eliminations : les branches des paires intragroupe (cahier des charges §7), pour l'audit ;
- Consolide  : balance hors intragroupe, agrégée par rubrique du compte de résultat et du bilan.
Usage : python excel/construire_classeur.py   (Excel doit être installé ; le classeur est reconstruit à neuf)
"""
import sys
from pathlib import Path

import win32com.client as win32

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent / "cloture"))
from referentiel import PAIRES, PLAN, SOCIETES  # noqa: E402

REQUETES = {
    "FEC": r'''let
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
    Solde''',
    "Balance": r'''let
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
    Paire''',
    "Eliminations": r'''let
    Lignes = Table.SelectRows(Balance, each [Paire] <> null),
    Tri = Table.Sort(Lignes, {{"Paire", Order.Ascending}, {"Societe", Order.Ascending}})
in
    Tri''',
    "Consolide": r'''let
    HorsGroupe = Table.SelectRows(Balance, each [Paire] = null),
    Plan = Excel.CurrentWorkbook(){[Name="tPlan"]}[Content],
    Joint = Table.NestedJoin(HorsGroupe, {"CompteNum"}, Plan, {"compte"}, "P", JoinKind.LeftOuter),
    Rubrique = Table.ExpandTableColumn(Joint, "P", {"rubrique"}, {"Rubrique"}),
    Groupe = Table.Group(Rubrique, {"Rubrique"}, {
        {"Mois", each Number.Round(List.Sum([Mois]), 2), type number},
        {"Cumul", each Number.Round(List.Sum([Cumul]), 2), type number}})
in
    Groupe''',
}


def tableau(ws, cellule, nom, entetes, lignes):
    r, c = ws.Range(cellule).Row, ws.Range(cellule).Column
    zone = lambda r1, r2: ws.Range(ws.Cells(r1, c), ws.Cells(r2, c + len(entetes) - 1))
    zone(r, r).Value = [entetes]
    zone(r + 1, r + len(lignes)).NumberFormat = "@"  # comptes et SIREN restent du texte
    zone(r + 1, r + len(lignes)).Value = lignes
    lo = ws.ListObjects.Add(1, zone(r, r + len(lignes)), None, 1)
    lo.Name = nom
    return lo


def retirer_chemin(xlsx):
    """Excel inscrit le dossier d'enregistrement (absPath) dans workbook.xml : on le retire du classeur publié."""
    import re
    import zipfile
    contenu = {}
    with zipfile.ZipFile(xlsx) as z:
        for n in z.namelist():
            contenu[n] = z.read(n)
    contenu["xl/workbook.xml"] = re.sub(rb"<mc:AlternateContent[^>]*><mc:Choice Requires=\"x15\"><x15ac:absPath[^>]*/></mc:Choice></mc:AlternateContent>",
                                        b"", contenu["xl/workbook.xml"])
    with zipfile.ZipFile(xlsx, "w", zipfile.ZIP_DEFLATED) as z:
        for n, data in contenu.items():
            z.writestr(n, data)


def main():
    sortie = ICI / "consolidation.xlsx"
    xl = win32.DispatchEx("Excel.Application")
    xl.Visible, xl.DisplayAlerts = False, False
    try:
        wb = xl.Workbooks.Add()
        ws = wb.Worksheets(1)
        ws.Name = "Paramètres"
        ws.Range("A1").Value = "Paramètres de la clôture (renseignés par le robot à chaque lancement)"
        ws.Range("A3:A4").Value = [["Dossier de dépôt des FEC"], ["Fin de la période clôturée"]]
        ws.Range("B3").Value = str(ICI.parent / "data" / "propre" / "depot")
        ws.Range("B4").Formula = "=DATE(2026,11,30)"
        ws.Range("B4").NumberFormatLocal = "jj/mm/aaaa"
        wb.Names.Add("pDossier", "='Paramètres'!$B$3")
        wb.Names.Add("pFin", "='Paramètres'!$B$4")
        tableau(ws, "A7", "tSocietes", ["code", "nom", "siren"], [[k, n, s] for k, (n, s) in SOCIETES.items()])
        ws.Columns("A:C").AutoFit()

        ref = wb.Worksheets.Add(After=ws)
        ref.Name = "Référentiel"
        tableau(ref, "A1", "tPlan", ["compte", "libelle", "rubrique"], [[k, l, r] for k, (l, r) in PLAN.items()])
        tableau(ref, "E1", "tElim", ["paire", "societe", "compte", "aux"],
                [[lib, soc, cpt, aux or ""] for lib, *br in PAIRES for soc, cpt, aux in br])
        ref.Columns("A:H").AutoFit()

        (ICI / "requetes").mkdir(exist_ok=True)
        for nom, m in REQUETES.items():
            wb.Queries.Add(nom, m)
            (ICI / "requetes" / f"{nom}.pq").write_text(m + chr(10), encoding="utf-8")  # lisible sans ouvrir Excel
        precedente = ref
        for nom, feuille in (("Consolide", "Consolidé"), ("Eliminations", "Éliminations")):
            f = wb.Worksheets.Add(After=precedente)
            f.Name = feuille
            source = f"OLEDB;Provider=Microsoft.Mashup.OleDb.1;Data Source=$Workbook$;Location={nom};Extended Properties=\"\""
            lo = f.ListObjects.Add(0, source, None, 1, f.Range("A1"))
            lo.Name = "t" + nom
            qt = lo.QueryTable
            qt.CommandType = 2
            qt.CommandText = [f"SELECT * FROM [{nom}]"]
            qt.Refresh(False)
            f.Columns("A:H").AutoFit()
            precedente = f
        ws.Range("B3").Value = r"C:\cheminers\le\dossier\de\depot"  # pas de chemin personnel dans le classeur publié
        if sortie.exists():
            sortie.unlink()
        wb.SaveAs(str(sortie), 51)
        wb.Close(False)
        retirer_chemin(sortie)
        print("classeur écrit :", sortie.name, "-", ", ".join(REQUETES))
    finally:
        xl.Quit()


if __name__ == "__main__":
    main()
