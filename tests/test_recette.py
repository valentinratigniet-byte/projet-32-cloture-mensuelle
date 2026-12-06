"""Recette (cahier des charges §9), rejouée par la CI : python tests/test_recette.py

1. Mois propre : aucun contrôle en échec ; une seule alerte, la vraie (réparation de 48 000 € à commenter).
2. Mois avec anomalies : chaque ligne du catalogue est détectée par le contrôle attendu, pour la bonne société.
3. Consolidation : éliminations nulles, bilan équilibré, résultat du compte de résultat = résultat au bilan.
(La concordance Power Query / Python au centime est vérifiée à chaque clôture par cloture/cloturer.py, qui a besoin d'Excel.)
"""
import csv
import subprocess
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ICI / "cloture"))
subprocess.run([sys.executable, str(ICI / "cloture" / "generer.py"), "2026-11"], check=True, capture_output=True)
from consolider import consolider, etats  # noqa: E402
from controles import controler  # noqa: E402

# 1. mois propre
res, valides = controler(ICI / "data" / "propre" / "depot", 2026, 11)
assert not [x for x in res if x["statut"] == "ÉCHEC"], [x["constat"] for x in res if x["statut"] == "ÉCHEC"]
alertes = [(x["controle"], x["societe"]) for x in res if x["statut"] != "OK"]
assert alertes == [("C8", "M")] and list(res[[i for i, x in enumerate(res) if x["statut"] != "OK"][0]]["lignes"]["compte"]) == ["615000"], alertes
print(f"1. mois propre : {len(res)} contrôles, aucune fausse alerte (seule la réparation de 48 000 € est à commenter)")

# 2. mois avec anomalies
res_a, _ = controler(ICI / "data" / "anomalies" / "depot", 2026, 11)
catalogue = list(csv.DictReader(open(ICI / "data" / "anomalies" / "catalogue.csv", encoding="utf-8"), delimiter=";"))
for a in catalogue:
    trouve = [x for x in res_a if x["controle"] == a["controle_attendu"] and x["societe"] == a["societe"] and x["statut"] != "OK"]
    assert trouve, f"non détectée : {a}"
    lignes = trouve[0]["lignes"]
    if a["controle_attendu"] in ("C1", "C2", "C3", "C4", "C5"):  # la pièce en cause est bien citée
        assert a["piece"] in set(lignes["PieceRef"]), (a, set(lignes["PieceRef"]))
    if a["controle_attendu"] == "C6":  # le mouvement du relevé absent du FEC est bien isolé
        assert (lignes["origine"] == "relevé seulement").sum() == 1 and lignes["libelle"].str.contains("FRAIS").all(), lignes
    print(f"   {a['controle_attendu']} {a['societe']} détectée : {a['description']}")
print(f"2. anomalies : {len(catalogue)}/{len(catalogue)} détectées par le contrôle attendu")

# 3. consolidation
r = consolider(valides, 2026, 11)
cr, resultat, actif, passif = etats(r)
assert round(actif.sum(), 2) == round(passif.sum(), 2), (actif.sum(), passif.sum())
assert int(r["cumul"].sum()) == 0  # toutes les rubriques, intragroupe éliminé : la balance consolidée est nulle
fr = lambda x: f"{x:,.2f}".replace(",", " ").replace(".", ",")
print(f"3. consolidation : bilan équilibré ({fr(actif.sum())} €), résultat cumulé {fr(resultat['cumul'])} €")
print("recette passée")
