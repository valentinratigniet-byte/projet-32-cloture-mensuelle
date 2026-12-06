"""Second calcul, indépendant de Power Query (exigence E4) : consolidation par rubrique, en centimes entiers.
Les mêmes règles (référentiel), un autre moteur : si les deux divergent d'un centime, la clôture s'arrête.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from referentiel import ORDRE_BILAN, ORDRE_CR, PAIRES, PLAN  # noqa: E402


def consolider(valides, an, mois):
    fin = pd.Timestamp(an, mois, 1) + pd.offsets.MonthEnd(0)
    debut = pd.Timestamp(an, mois, 1)
    elim = {(soc, cpt, aux or "") for _, *br in PAIRES for soc, cpt, aux in br}
    lignes = []
    for k, v in valides.items():
        v = v[v["date"] <= fin]
        aux = v["CompAuxNum"].where(v["CompteNum"].isin(["411000", "401000"]), "")
        cle = list(zip([k] * len(v), v["CompteNum"], aux))
        v = v.assign(elimine=[c in elim for c in cle], mois=v["solde"].where(v["date"] >= debut, 0))
        lignes.append(v[~v["elimine"]])
    t = pd.concat(lignes)
    t["rubrique"] = t["CompteNum"].map(lambda c: PLAN[c][1])
    r = t.groupby("rubrique")[["mois", "solde"]].sum().astype(int).rename(columns={"solde": "cumul"})
    return r.reindex(ORDRE_CR + ORDRE_BILAN, fill_value=0)


def etats(r):
    """Compte de résultat et bilan présentés (euros, signes de lecture : produits et passif positifs)."""
    cr = pd.DataFrame({"mois": -r.loc[ORDRE_CR, "mois"], "cumul": -r.loc[ORDRE_CR, "cumul"]}) / 100
    cr.index = [i[3:] for i in cr.index]
    resultat = cr.sum()
    actif = r.loc[[i for i in ORDRE_BILAN if i.startswith("BA")], "cumul"] / 100
    passif = -r.loc[[i for i in ORDRE_BILAN if i.startswith("BP")], "cumul"] / 100
    actif.index = [i[3:] for i in actif.index]
    passif.index = [i[3:] for i in passif.index]
    passif["Résultat de l'exercice"] = resultat["cumul"]
    return cr, resultat, actif, passif
