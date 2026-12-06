"""Chaîne de clôture complète, lancée par le robot (Power Automate Desktop) ou à la main.

1. vérifie le dépôt des 3 FEC et des 3 relevés (RG1) ;
2. passe les 8 contrôles ; si un contrôle bloquant échoue : rapport d'anomalies, arrêt (RG3) ;
3. actualise la consolidation Power Query (excel/consolidation.xlsx) sur le dossier et la période ;
4. refait la consolidation en Python et compare au centime (E4) ;
5. produit le pack de clôture (Excel + PDF) et la check-list horodatée (E5, E6).
Tout est écrit dans sortie/AAAA-MM/ : relancer la chaîne réécrit le mois, sans toucher aux autres (E7).

Codes de sortie (lus par le robot) : 0 pack prêt ; 1 dépôt incomplet ; 2 contrôle bloquant ; 3 écart entre les deux calculs.
Usage : python cloture/cloturer.py DOSSIER_DE_DEPOT AAAA-MM
"""
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from consolider import consolider, etats  # noqa: E402
from controles import controler, euros, fin_de_mois  # noqa: E402
from referentiel import SOCIETES  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent
PETROL, AMBRE, GRIS, VERT, ROUGE = "137A8B", "E4A93C", "EEF3F4", "2FA36B", "D9534F"
EUR = '#,##0 "€";-#,##0 "€";"–"'
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]


class CheckList:
    def __init__(self):
        self.etapes = []

    def noter(self, etape, qui, statut, detail=""):
        self.etapes.append({"Étape": etape, "Responsable": qui, "Statut": statut, "Détail": detail,
                            "Horodatage": datetime.now().strftime("%d/%m/%Y %H:%M:%S") if statut != "À faire" else ""})


# ------------------------------------------------------------------ mise en forme Excel
def entete(ws, titre, sous_titre, largeur):
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=largeur)
    ws["A1"] = titre
    ws["A1"].font = Font(bold=True, size=14, color="FFFFFF")
    ws["A1"].fill = PatternFill("solid", fgColor=PETROL)
    ws.row_dimensions[1].height = 26
    ws["A2"] = sous_titre
    ws["A2"].font = Font(italic=True, color="5A6B6E")
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_options.horizontalCentered = True


def tableau(ws, ligne, colonnes, lignes, formats=None, totaux=()):
    fin = Side(style="thin", color="D0D9DB")
    for j, c in enumerate(colonnes, 1):
        x = ws.cell(ligne, j, c)
        x.font, x.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor=PETROL)
        x.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for i, valeurs in enumerate(lignes, 1):
        for j, v in enumerate(valeurs, 1):
            x = ws.cell(ligne + i, j, v)
            x.border = Border(bottom=fin)
            x.alignment = Alignment(vertical="top", wrap_text=isinstance(v, str) and len(v) > 40)
            if formats and formats.get(j):
                x.number_format = formats[j]
            if i % 2 == 0:
                x.fill = PatternFill("solid", fgColor=GRIS)
            if valeurs[0] in totaux:
                x.font = Font(bold=True)
    return ligne + len(lignes) + 2


def largeurs(ws, valeurs):
    for j, w in enumerate(valeurs, 1):
        ws.column_dimensions[get_column_letter(j)].width = w


def pack(sortie, an, mois, res, r, r_prec, check):
    libelle = f"{MOIS[mois - 1]} {an}"
    cr, resultat, actif, passif = etats(r)
    cr_p, resultat_p, _, _ = etats(r_prec)
    wb = Workbook()

    # Synthèse
    ws = wb.active
    ws.title = "Synthèse"
    entete(ws, f"Groupe Démo : pack de clôture de {libelle}", "Données fictives. Consolidation Power Query, vérifiée par un second calcul indépendant.", 5)
    ca, ca_p = cr.loc["Chiffre d'affaires", "mois"], cr_p.loc["Chiffre d'affaires", "mois"]
    tresorerie = actif["Trésorerie"]
    kpi = [("Chiffre d'affaires du mois", ca, ca_p), ("Résultat du mois", resultat["mois"], resultat_p["mois"]),
           ("Marge nette du mois", resultat["mois"] / ca, resultat_p["mois"] / ca_p),
           ("Résultat cumulé de l'exercice", resultat["cumul"], resultat_p["cumul"]),
           ("Trésorerie consolidée en fin de mois", tresorerie, None)]
    lignes = [[k, v, p, (v - p) if p is not None else None, (v / p - 1) if p not in (None, 0) and "Marge" not in k else None] for k, v, p in kpi]
    n = tableau(ws, 4, ["Indicateur", libelle, f"{MOIS[mois - 2]} {an}" if mois > 1 else "mois précédent", "Écart", "Écart %"],
                lignes, {2: EUR, 3: EUR, 4: EUR, 5: "0.0 %"})
    for col in (2, 3, 4):
        ws.cell(7, col).number_format = "0.0 %"
    echecs = [x for x in res if x["statut"] == "ÉCHEC"]
    surveiller = [x for x in res if x["statut"] == "À SURVEILLER"]
    ws.cell(n, 1, "Contrôles").font = Font(bold=True, color=PETROL, size=12)
    ws.cell(n + 1, 1, f"{len(res) - len(echecs) - len(surveiller)} contrôles conformes sur {len(res)}, {len(echecs)} en échec, "
                      f"{len(surveiller)} à surveiller (détail : onglet Contrôles).")
    ws.cell(n + 3, 1, "Commentaire du contrôleur de gestion").font = Font(bold=True, color=PETROL, size=12)
    ws.cell(n + 4, 1, "À rédiger avant validation (RG7).").font = Font(italic=True, color=AMBRE)
    largeurs(ws, [38, 18, 18, 16, 12])

    # Compte de résultat
    ws = wb.create_sheet("Compte de résultat")
    entete(ws, f"Compte de résultat consolidé : {libelle}", "En euros. Produits positifs, charges négatives. Intragroupe éliminé.", 5)
    lignes = [[k, cr.loc[k, "mois"], cr_p.loc[k, "mois"], cr.loc[k, "mois"] - cr_p.loc[k, "mois"], cr.loc[k, "cumul"]] for k in cr.index]
    lignes.append(["Résultat", resultat["mois"], resultat_p["mois"], resultat["mois"] - resultat_p["mois"], resultat["cumul"]])
    tableau(ws, 4, ["Rubrique", "Mois", "Mois précédent", "Écart", "Cumul de l'exercice"], lignes, {k: EUR for k in range(2, 6)}, totaux=("Résultat",))
    largeurs(ws, [34, 18, 18, 16, 20])

    # Bilan
    ws = wb.create_sheet("Bilan")
    entete(ws, f"Bilan consolidé au {fin_de_mois(an, mois):%d/%m/%Y}", "En euros. Titres de participation éliminés contre le capital des filiales.", 4)
    la, lp, vide = [[k, v] for k, v in actif.items()], [[k, v] for k, v in passif.items()], ["", None]
    lignes = [(la[i] if i < len(la) else vide) + (lp[i] if i < len(lp) else vide) for i in range(max(len(la), len(lp)))]
    lignes.append(["Total actif", actif.sum(), "Total passif", passif.sum()])
    tableau(ws, 4, ["Actif", "Montant", "Passif", "Montant"], lignes, {2: EUR, 4: EUR}, totaux=("Total actif",))
    largeurs(ws, [30, 18, 30, 18])

    # Contrôles
    ws = wb.create_sheet("Contrôles")
    entete(ws, "Contrôles de clôture", "Bloquant en échec = clôture arrêtée. À surveiller = point à commenter.", 5)
    lignes = [[x["controle"], x["nom"], f"{x['societe']} · {SOCIETES[x['societe']][0]}", x["statut"], x["constat"]] for x in res]
    tableau(ws, 4, ["N°", "Contrôle", "Société", "Statut", "Constat"], lignes)
    for i, x in enumerate(res, 5):
        ws.cell(i, 4).font = Font(bold=True, color={"OK": VERT, "ÉCHEC": ROUGE}.get(x["statut"], AMBRE))
    largeurs(ws, [6, 24, 24, 14, 80])

    # Écarts à commenter
    ws = wb.create_sheet("Écarts à commenter")
    entete(ws, "Écarts à commenter (RG6)", "Variation de plus de 30 % et de plus de 10 000 € par rapport au mois précédent.", 6)
    lignes = []
    for x in res:
        if x["controle"] == "C8" and not x["lignes"].empty:
            for _, l in x["lignes"].iterrows():
                lignes.append([x["societe"], f"{l['compte']} {l['libelle']}", l["mois"] / 100, l["mois_precedent"] / 100, l["variation"] / 100, ""])
    if not lignes:
        lignes = [["", "Aucun écart au-delà des seuils ce mois-ci.", None, None, None, ""]]
    tableau(ws, 4, ["Société", "Compte", "Mois", "Mois précédent", "Variation", "Commentaire du contrôleur"], lignes, {3: EUR, 4: EUR, 5: EUR})
    largeurs(ws, [9, 34, 15, 15, 15, 50])

    # Check-list
    ws = wb.create_sheet("Check-list")
    entete(ws, "Check-list de clôture", "Chaque étape, son responsable, son statut et son horodatage.", 5)
    tableau(ws, 4, list(check.etapes[0]), [list(e.values()) for e in check.etapes])
    largeurs(ws, [40, 22, 12, 60, 20])

    xlsx = sortie / f"pack_cloture_{an}-{mois:02d}.xlsx"
    wb.save(xlsx)
    return xlsx


def excel():
    import win32com.client as win32
    xl = win32.DispatchEx("Excel.Application")
    xl.Visible, xl.DisplayAlerts = False, False
    return xl


def rafraichir(xl, depot, an, mois, sortie):
    """Copie le classeur de consolidation dans la sortie, y règle les paramètres et actualise Power Query."""
    copie = sortie / f"consolidation_{an}-{mois:02d}.xlsx"
    shutil.copy(RACINE / "excel" / "consolidation.xlsx", copie)
    wb = xl.Workbooks.Open(str(copie))
    p = wb.Worksheets("Paramètres")
    p.Range("B3").Value = str(Path(depot).resolve())
    p.Range("B4").Formula = f"=DATE({an},{mois},{fin_de_mois(an, mois).day})"
    for lo_feuille in ("Consolidé", "Éliminations"):
        wb.Worksheets(lo_feuille).ListObjects(1).QueryTable.Refresh(False)
    xl.CalculateUntilAsyncQueriesDone()
    valeurs = wb.Worksheets("Consolidé").ListObjects(1).Range.Value
    wb.Save()
    wb.Close(False)
    t = pd.DataFrame(valeurs[1:], columns=valeurs[0]).set_index("Rubrique")
    return (t[["Mois", "Cumul"]].astype(float) * 100).round().astype(int).rename(columns=str.lower)


def rapport_anomalies(sortie, an, mois, res):
    with pd.ExcelWriter(sortie / f"rapport_anomalies_{an}-{mois:02d}.xlsx") as w:
        pd.DataFrame([{k: x[k] for k in ("controle", "nom", "societe", "statut", "constat")} for x in res]).to_excel(w, sheet_name="Synthèse", index=False)
        for x in res:
            if x["statut"] != "OK" and not x["lignes"].empty:
                x["lignes"].drop(columns=[c for c in ("debit", "credit", "solde", "date") if c in x["lignes"].columns]).to_excel(
                    w, sheet_name=f"{x['controle']} {x['societe']}", index=False)


def main():
    depot, periode = sys.argv[1], sys.argv[2]
    an, mois = map(int, periode.split("-"))
    sortie = RACINE / "sortie" / periode
    sortie.mkdir(parents=True, exist_ok=True)
    for f in sortie.iterdir():  # E7 : on réécrit le mois clôturé, et lui seul
        f.unlink()
    debut = time.perf_counter()
    check = CheckList()

    attendus = [f"{s}FEC{fin_de_mois(an, mois):%Y%m%d}.txt" for _, s in SOCIETES.values()] + \
               [f"releve_{s}_{an}{mois:02d}.csv" for _, s in SOCIETES.values()]
    manquants = [f for f in attendus if not (Path(depot) / f).exists()]
    check.noter("Dépôt des 3 FEC et des 3 relevés", "Robot", "OK" if not manquants else "ÉCHEC",
                "6 fichiers présents" if not manquants else "manquants : " + ", ".join(manquants))
    if manquants:
        print("DÉPÔT INCOMPLET :", ", ".join(manquants))
        sys.exit(1)

    res, valides = controler(depot, an, mois)
    for c in sorted({x["controle"] for x in res}):
        lot = [x for x in res if x["controle"] == c]
        statut = "ÉCHEC" if any(x["statut"] == "ÉCHEC" for x in lot) else "À SURVEILLER" if any(x["statut"] == "À SURVEILLER" for x in lot) else "OK"
        check.noter(f"{c} {lot[0]['nom']}", "Robot", statut, " ; ".join(f"{x['societe']} : {x['constat']}" for x in lot if x["statut"] != "OK"))
    if any(x["statut"] == "ÉCHEC" for x in res):
        rapport_anomalies(sortie, an, mois, res)
        pd.DataFrame(check.etapes).to_csv(sortie / "check-list.csv", sep=";", index=False, encoding="utf-8-sig")
        print("CONTRÔLE BLOQUANT :", " | ".join(f"{x['controle']} {x['societe']} {x['constat']}" for x in res if x["statut"] == "ÉCHEC"))
        sys.exit(2)

    xl = excel()
    try:
        pq = rafraichir(xl, depot, an, mois, sortie)
        check.noter("Consolidation et éliminations (Power Query)", "Robot", "OK", f"{len(pq)} rubriques")
        py = consolider(valides, an, mois)
        ecart = (py - pq.reindex(py.index).fillna(0).astype(int)).abs().to_numpy().max()
        check.noter("Recalcul indépendant (Python)", "Robot", "OK" if ecart == 0 else "ÉCHEC",
                    "identique au centime" if ecart == 0 else f"écart maximal {euros(int(ecart))}")
        if ecart:
            pd.DataFrame(check.etapes).to_csv(sortie / "check-list.csv", sep=";", index=False, encoding="utf-8-sig")
            print("ÉCART ENTRE POWER QUERY ET LE RECALCUL :", euros(int(ecart)))
            sys.exit(3)
        prec = (an, mois - 1) if mois > 1 else (an - 1, 12)
        r_prec = consolider(valides, *prec)
        check.noter("Pack de clôture (Excel + PDF)", "Robot", "OK", f"durée de la chaîne : {time.perf_counter() - debut:.0f} s")
        check.noter("Commentaire des écarts", "Contrôleur de gestion", "À faire")
        check.noter("Validation et envoi à la direction", "Contrôleur de gestion", "À faire")
        xlsx = pack(sortie, an, mois, res, pq.reindex(py.index).fillna(0).astype(int), r_prec, check)
        wb = xl.Workbooks.Open(str(xlsx))
        wb.ExportAsFixedFormat(0, str(xlsx.with_suffix(".pdf")))
        wb.Close(False)
    finally:
        xl.Quit()
    pd.DataFrame(check.etapes).to_csv(sortie / "check-list.csv", sep=";", index=False, encoding="utf-8-sig")
    print(f"PACK PRÊT en {time.perf_counter() - debut:.0f} s :", xlsx.with_suffix(".pdf").name)


if __name__ == "__main__":
    main()
