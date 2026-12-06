"""Les 8 contrôles de clôture du cahier des charges (§6), sur les 3 FEC et les 3 relevés bancaires d'un dossier de dépôt.

Chaque contrôle rend, par société : statut (OK, ÉCHEC, À SURVEILLER), un constat en une phrase et les lignes en cause.
Un ÉCHEC d'un contrôle bloquant arrête la clôture (RG3).
Usage : python cloture/controles.py DOSSIER_DE_DEPOT AAAA-MM
"""
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from referentiel import COLONNES_FEC, PAIRES, PLAN, SEUIL_VARIATION, SOCIETES, TOLERANCE  # noqa: E402

BLOQUANTS = {"C1", "C2", "C3", "C4", "C6", "C7"}
NOMS = {"C1": "Format FEC", "C2": "Équilibre des écritures", "C3": "Plan de comptes", "C4": "Période",
        "C5": "Doublons", "C6": "Rapprochement bancaire", "C7": "Réciprocité intragroupe", "C8": "Revue analytique"}


def euros(cents):
    return f"{cents / 100:,.2f} €".replace(",", " ").replace(".", ",")


def fin_de_mois(an, mois):
    return (date(an, mois, 28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)


def lire(depot, an, mois):
    """Lit les 3 FEC en texte brut (C1 a besoin de voir les valeurs telles quelles), puis convertit ce qui peut l'être."""
    fec, releves = {}, {}
    for k, (_, siren) in SOCIETES.items():
        f = Path(depot) / f"{siren}FEC{fin_de_mois(an, mois):%Y%m%d}.txt"
        d = pd.read_csv(f, sep="|", dtype=str, keep_default_na=False, encoding="utf-8")
        d["date"] = pd.to_datetime(d["EcritureDate"], format="%Y%m%d", errors="coerce")
        for col in ("Debit", "Credit"):
            d[col.lower()] = pd.to_numeric(d[col].str.replace(",", ".", regex=False), errors="coerce").mul(100).round().astype("Int64")
        d["solde"] = d["debit"] - d["credit"]
        fec[k] = d
        r = pd.read_csv(Path(depot) / f"releve_{siren}_{an}{mois:02d}.csv", sep=";", dtype={"montant": str})
        r["cents"] = r["montant"].astype(float).mul(100).round().astype(int)
        releves[k] = r
    return fec, releves


def resultat(ctrl, soc, ok, constat, lignes=None, surveiller=False):
    statut = "OK" if ok else ("À SURVEILLER" if surveiller or ctrl not in BLOQUANTS else "ÉCHEC")
    return {"controle": ctrl, "nom": NOMS[ctrl], "societe": soc, "statut": statut, "constat": constat,
            "lignes": lignes if lignes is not None else pd.DataFrame()}


def controler(depot, an, mois):
    fec, releves = lire(depot, an, mois)
    fin, debut_ex = pd.Timestamp(fin_de_mois(an, mois)), pd.Timestamp(an, 1, 1)
    debut_mois = pd.Timestamp(an, mois, 1)
    res = []
    valides = {}
    for k, d in fec.items():
        # C1 format : colonnes, dates AAAAMMJJ, montants numériques
        manque = [c for c in COLONNES_FEC if c not in d.columns]
        mauvais = d[d["date"].isna() | d["debit"].isna() | d["credit"].isna()] if not manque else d
        ok = not manque and mauvais.empty
        res.append(resultat("C1", k, ok, "18 colonnes conformes, dates et montants lisibles" if ok else
                            (f"colonnes manquantes : {', '.join(manque)}" if manque else f"{len(mauvais)} ligne(s) illisible(s)"), mauvais))
        v = d.drop(mauvais.index) if not manque else d.iloc[0:0]
        valides[k] = v
        # C2 équilibre de chaque écriture
        e = v.groupby(["JournalCode", "EcritureNum"])["solde"].sum()
        e = e[e != 0]
        res.append(resultat("C2", k, e.empty, f"{v['EcritureNum'].nunique()} écritures équilibrées" if e.empty else
                            f"{len(e)} écriture(s) déséquilibrée(s), écart total {euros(int(e.abs().sum()))}",
                            v[v.set_index(["JournalCode", "EcritureNum"]).index.isin(e.index)]))
        # C3 plan de comptes
        hors = v[~v["CompteNum"].isin(PLAN)]
        res.append(resultat("C3", k, hors.empty, "tous les comptes sont au plan" if hors.empty else
                            f"{hors['CompteNum'].nunique()} compte(s) hors plan : {', '.join(sorted(hors['CompteNum'].unique()))}", hors))
        # C4 période
        hors = v[(v["date"] < debut_ex) | (v["date"] > fin)]
        res.append(resultat("C4", k, hors.empty, f"toutes les écritures sont entre le {debut_ex:%d/%m} et le {fin:%d/%m/%Y}" if hors.empty else
                            f"{hors['EcritureNum'].nunique()} écriture(s) hors période", hors))
        # C5 doublons : mêmes lignes dans deux écritures différentes
        cle = ["JournalCode", "EcritureDate", "PieceRef", "CompteNum", "CompAuxNum", "Debit", "Credit", "EcritureLib"]
        n = v.groupby(cle)["EcritureNum"].transform("nunique")
        dbl = v[n > 1]
        res.append(resultat("C5", k, dbl.empty, "aucun doublon" if dbl.empty else
                            f"{dbl['PieceRef'].nunique()} pièce(s) saisie(s) deux fois : {', '.join(sorted(dbl['PieceRef'].unique()))}", dbl))
        # C6 rapprochement bancaire : solde 512 du FEC = solde de clôture du relevé, mouvements non rapprochés
        r = releves[k]
        solde_fec = int(v.loc[(v["CompteNum"] == "512000") & (v["date"] <= fin), "solde"].sum())
        solde_rel = int(r.loc[r["libelle"] == "SOLDE DE CLOTURE", "cents"].iloc[0])
        mv_rel = r[~r["libelle"].str.startswith("SOLDE")].assign(date=lambda x: pd.to_datetime(x["date"]))
        mv_fec = v[(v["CompteNum"] == "512000") & (v["date"] >= debut_mois) & (v["date"] <= fin)]
        a = mv_rel.assign(n=mv_rel.groupby(["date", "cents"]).cumcount())[["date", "cents", "n", "libelle"]]
        b = mv_fec.assign(cents=mv_fec["solde"].astype(int))
        b = b.assign(n=b.groupby(["date", "cents"]).cumcount())[["date", "cents", "n", "PieceRef"]]
        m = a.merge(b, on=["date", "cents", "n"], how="outer", indicator=True)
        non_rap = m[m["_merge"] != "both"].assign(origine=lambda x: x["_merge"].map({"left_only": "relevé seulement", "right_only": "FEC seulement"}))
        ecart = solde_fec - solde_rel
        res.append(resultat("C6", k, abs(ecart) <= TOLERANCE * 100,
                            f"solde banque {euros(solde_fec)} = relevé" if abs(ecart) <= TOLERANCE * 100 else
                            f"solde banque {euros(solde_fec)}, relevé {euros(solde_rel)} : écart {euros(ecart)}, "
                            f"{len(non_rap)} mouvement(s) non rapproché(s)", non_rap.drop(columns="_merge")))

    # C7 réciprocité intragroupe (cumul de l'exercice, ou solde de bilan)
    lignes7 = []
    for lib, *branches in PAIRES:
        soldes = []
        for soc, compte, aux in branches:
            v = valides[soc]
            sel = (v["CompteNum"] == compte) & (v["date"] <= fin)
            if aux:
                sel &= v["CompAuxNum"] == aux
            soldes.append(int(v.loc[sel, "solde"].sum()))
        lignes7.append({"paire": lib, "societes": f"{branches[0][0]} / {branches[1][0]}",
                        "solde_1": soldes[0], "solde_2": soldes[1], "ecart": soldes[0] + soldes[1]})
    t7 = pd.DataFrame(lignes7)
    for k in SOCIETES:
        mine = t7[t7["societes"].str.contains(k) & (t7["ecart"].abs() > TOLERANCE * 100)]
        res.append(resultat("C7", k, mine.empty, "toutes les paires intragroupe concordent" if mine.empty else
                            f"{len(mine)} paire(s) en écart : " + " ; ".join(f"{p} ({euros(e)})" for p, e in zip(mine['paire'], mine['ecart'])), mine))

    # C8 revue analytique : comptes de résultat, mois clôturé contre mois précédent
    prec = debut_mois - pd.offsets.MonthBegin(1)
    taux, absolu = SEUIL_VARIATION
    for k, v in valides.items():
        cr = v[v["CompteNum"].map(lambda c: PLAN.get(c, ("", ""))[1].startswith("CR"))]
        mois_cr = cr.assign(p=cr["date"].dt.to_period("M")).groupby(["CompteNum", "p"])["solde"].sum().unstack(fill_value=0)
        cur, avant = mois_cr.get(debut_mois.to_period("M"), 0), mois_cr.get(prec.to_period("M"), 0)
        t = pd.DataFrame({"compte": mois_cr.index, "libelle": [PLAN[c][0] for c in mois_cr.index], "mois": cur, "mois_precedent": avant})
        t["variation"] = t["mois"] - t["mois_precedent"]
        t = t[(t["variation"].abs() > absolu * 100) & (t["variation"].abs() > taux * t["mois_precedent"].abs())].reset_index(drop=True)
        res.append(resultat("C8", k, t.empty, "aucune variation au-delà des seuils" if t.empty else
                            f"{len(t)} poste(s) à commenter : " + " ; ".join(f"{c} {l} ({euros(int(x))})" for c, l, x in zip(t["compte"], t["libelle"], t["variation"])), t))
    return res, valides


def main():
    depot, periode = sys.argv[1], sys.argv[2]
    an, mois = map(int, periode.split("-"))
    res, _ = controler(depot, an, mois)
    for r in res:
        print(f"{r['controle']} {r['nom']:<24} {r['societe']}  {r['statut']:<13} {r['constat']}")
    sys.exit(2 if any(r["statut"] == "ÉCHEC" for r in res) else 0)


if __name__ == "__main__":
    main()
