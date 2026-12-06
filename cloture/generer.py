"""Génère les données du Groupe Démo (fictif) : un FEC par société (1er janvier -> fin du mois clôturé) et un relevé
bancaire du mois, en deux versions :
- data/propre/      : une comptabilité sans erreur (la recette exige zéro alerte) ;
- data/anomalies/   : la même, avec 8 anomalies injectées dans le mois clôturé ; catalogue.csv les liste, plus l'événement réel à commenter (C8).
Montants en centimes (entiers) jusqu'à l'écriture du fichier : aucune erreur d'arrondi.
Usage : python cloture/generer.py [AAAA-MM]   (défaut 2026-11)
"""
import copy
import csv
import random
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from referentiel import AUX_GROUPE, COLONNES_FEC, PLAN, SOCIETES  # noqa: E402

ICI = Path(__file__).resolve().parent.parent
JOURNAUX = {"AN": "A-nouveaux", "VE": "Ventes", "AC": "Achats", "BQ": "Banque", "OD": "Opérations diverses", "PA": "Paie"}
TVA = 0.20


def c(euros):
    return int(round(euros * 100))


class Compta:
    def __init__(self, code):
        self.code, self.ecritures, self.num = code, [], 0

    def ecrire(self, jr, d, piece, lib, mvts):
        """mvts : (compte, aux, montant en centimes) ; positif = débit, négatif = crédit."""
        assert sum(m for _, _, m in mvts) == 0, (self.code, piece, mvts)
        self.num += 1
        self.ecritures.append({"jr": jr, "num": f"{jr}{self.num:06d}", "d": d, "piece": piece, "lib": lib,
                               "lignes": [(cpt, aux or "", m) for cpt, aux, m in mvts if m]})


def tiers(aux):
    if aux in AUX_GROUPE:
        return SOCIETES[AUX_GROUPE[aux]][0]
    return ("Client " if aux.startswith("C") else "Fournisseur ") + aux


def jours_ouvres(an, mois):
    d, fin = date(an, mois, 1), (date(an, mois, 28) + timedelta(days=4)).replace(day=1)
    return [d + timedelta(days=k) for k in range((fin - d).days) if (d + timedelta(days=k)).weekday() < 5]


def fin_de_mois(an, mois):
    return (date(an, mois, 28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)


def generer(an, mois_clos):
    R = random.Random(32)
    G = {k: Compta(k) for k in SOCIETES}
    M, A, B = G["M"], G["A"], G["B"]
    j1 = date(an, 1, 1)
    # --- à-nouveaux (bilans d'ouverture équilibrés)
    M.ecrire("AN", j1, "AN", "A-nouveaux", [("215400", "", c(400_000)), ("281540", "", -c(120_000)),
             ("261100", "", c(50_000)), ("261200", "", c(30_000)), ("274100", "", c(240_000)),
             ("512000", "", c(650_000)), ("411000", "C001", c(520_000)), ("411000", "C002", c(480_000)),
             ("401000", "F001", -c(310_000)), ("401000", "F002", -c(240_000)), ("164000", "", -c(300_000)),
             ("101300", "", -c(500_000)), ("106800", "", -c(900_000))])
    A.ecrire("AN", j1, "AN", "A-nouveaux", [("218200", "", c(600_000)), ("281820", "", -c(210_000)),
             ("512000", "", c(140_000)), ("411000", "C101", c(108_000)), ("401000", "F101", -c(35_000)),
             ("101300", "", -c(50_000)), ("106800", "", -c(553_000))])
    B.ecrire("AN", j1, "AN", "A-nouveaux", [("215400", "", c(90_000)), ("281540", "", -c(30_000)),
             ("512000", "", c(95_000)), ("411000", "C201", c(90_000)), ("401000", "F201", -c(12_000)),
             ("168100", "", -c(240_000)), ("101300", "", -c(30_000)), ("106800", "", c(37_000))])
    reglements = []  # (date, société, compte tiers, aux, montant TTC centimes, pièce) à régler plus tard
    for s, aux, cpt, mt in (("M", "C001", "411000", 520_000), ("M", "C002", "411000", 480_000),
                            ("M", "F001", "401000", 310_000), ("M", "F002", "401000", 240_000),
                            ("A", "C101", "411000", 108_000), ("A", "F101", "401000", 35_000),
                            ("B", "C201", "411000", 90_000), ("B", "F201", "401000", 12_000)):
        reglements.append((date(an, 1, R.randint(10, 31)), s, cpt, aux, c(mt), "AN"))

    pret = c(240_000)
    for mois in range(1, mois_clos + 1):
        ouvres, fdm = jours_ouvres(an, mois), fin_de_mois(an, mois)
        saison = 1 + 0.05 * ((mois % 4) - 1.5) / 1.5

        def facture_vente(soc, cli, ht, compte_produit, piece, lib, d):
            tva = int(round(ht * TVA))
            G[soc].ecrire("VE", d, piece, lib, [("411000", cli, ht + tva), (compte_produit, "", -ht), ("445710", "", -tva)])
            return ht + tva

        def facture_achat(soc, frs, ht, compte_charge, piece, lib, d):
            tva = int(round(ht * TVA))
            G[soc].ecrire("AC", d, piece, lib, [(compte_charge, "", ht), ("445660", "", tva), ("401000", frs, -(ht + tva))])
            return ht + tva

        # ventes externes, achats externes
        for soc, n, moyenne, compte, prefixe, nb_cli in (("M", 55, 16_000, "707000", "C0", 40), ("A", 14, 6_400, "706000", "C1", 8),
                                                         ("B", 16, 4_700, "706000", "C2", 12)):
            for k in range(n):
                d = R.choice(ouvres)
                ht = c(moyenne * saison * R.uniform(0.6, 1.4))
                cli = f"{prefixe}{R.randint(1, nb_cli):02d}"
                ttc = facture_vente(soc, cli, ht, compte, f"F{soc}{mois:02d}{k:03d}", f"Facture {tiers(cli)}", d)
                reglements.append((d + timedelta(days=R.randint(30, 60)), soc, "411000", cli, ttc, f"F{soc}{mois:02d}{k:03d}"))
        for soc, n, moyenne, compte in (("M", 30, 17_500, "607000"), ("M", 6, 3_000, "624200"), ("A", 4, 3_000, "615000"),
                                        ("M", 1, 3_000, "615000"), ("B", 2, 1_200, "615000")):
            for k in range(n):
                d = R.choice(ouvres)
                frs = f"F{'0' if soc == 'M' else '1' if soc == 'A' else '2'}{R.randint(1, 20):02d}"
                piece = f"A{soc}{compte[:3]}{mois:02d}{k:03d}"
                ttc = facture_achat(soc, frs, c(moyenne * R.uniform(0.7, 1.3)), compte, piece, f"Facture {tiers(frs)}", d)
                reglements.append((d + timedelta(days=R.randint(30, 45)), soc, "401000", frs, ttc, piece))
        for soc, loyer, deplacements, telecom in (("M", 12_000, 2_000, 1_200), ("A", 6_000, 900, 600), ("B", 4_000, 700, 400)):
            for compte, mt, lib in (("613200", loyer, "Loyer"), ("625100", deplacements, "Notes de frais"), ("626000", telecom, "Télécom")):
                frs = f"F{'0' if soc == 'M' else '1' if soc == 'A' else '2'}9{compte[3]}"
                piece = f"A{soc}{compte[:4]}{mois:02d}"
                ttc = facture_achat(soc, frs, c(mt * R.uniform(0.9, 1.1)), compte, piece, f"{lib} {mois:02d}/{an}", ouvres[0])
                reglements.append((ouvres[min(4, len(ouvres) - 1)], soc, "401000", frs, ttc, piece))

        # intragroupe : transport A -> M, frais de siège M -> A et M -> B (payés le 10 du mois suivant)
        d = [x for x in ouvres if x.day >= 25][0]
        ht = c(60_000 * saison * R.uniform(0.95, 1.05))
        facture_vente("A", "GRPM", ht, "706200", f"FA-GRP{mois:02d}", "Transport du mois pour Démo Distribution", d)
        ttc = facture_achat("M", "GRPA", ht, "624100", f"FA-GRP{mois:02d}", "Transport du mois, Démo Logistique", d)
        reglements += [(date(an, mois, 10) + timedelta(days=31), "M", "401000", "GRPA", ttc, f"FA-GRP{mois:02d}"),
                       (date(an, mois, 10) + timedelta(days=31), "A", "411000", "GRPM", ttc, f"FA-GRP{mois:02d}")]
        for fil, compte, mt in (("A", "706410", 6_000), ("B", "706420", 4_800)):
            ttc = facture_vente("M", f"GRP{fil}", c(mt), compte, f"FS-{fil}{mois:02d}", f"Frais de siège {mois:02d}/{an}", d)
            facture_achat(fil, "GRPM", c(mt), "622600", f"FS-{fil}{mois:02d}", f"Frais de siège {mois:02d}/{an}", d)
            reglements += [(date(an, mois, 10) + timedelta(days=31), "M", "411000", f"GRP{fil}", ttc, f"FS-{fil}{mois:02d}"),
                           (date(an, mois, 10) + timedelta(days=31), fil, "401000", "GRPM", ttc, f"FS-{fil}{mois:02d}")]

        # prêt M -> B : échéance le 5 (capital 4 000 €, intérêts 3 % l'an sur le restant dû)
        d5 = [x for x in ouvres if x.day >= 5][0]
        interets = int(round(pret * 0.03 / 12))
        B.ecrire("BQ", d5, f"PRET{mois:02d}", "Échéance prêt groupe", [("168100", "", c(4_000)), ("661100", "", interets), ("512000", "", -(c(4_000) + interets))])
        M.ecrire("BQ", d5, f"PRET{mois:02d}", "Échéance prêt groupe", [("512000", "", c(4_000) + interets), ("274100", "", -c(4_000)), ("762100", "", -interets)])
        pret -= c(4_000)
        interets_banque = c(900 - 15 * mois)
        M.ecrire("BQ", d5, f"EMP{mois:02d}", "Échéance emprunt bancaire", [("164000", "", c(5_000)), ("661160", "", interets_banque), ("512000", "", -(c(5_000) + interets_banque))])

        # paie (fin de mois), charges sociales payées le 15 du mois suivant, amortissements, frais bancaires
        for soc, brut, cpt_amort, amort in (("M", 120_000, "281540", 5_000), ("A", 70_000, "281820", 8_000), ("B", 40_000, "281540", 1_500)):
            brut_c = c(brut * R.uniform(0.98, 1.02))
            net, patronal = int(round(brut_c * 0.78)), int(round(brut_c * 0.42))
            G[soc].ecrire("PA", fdm, f"PAIE{mois:02d}", f"Paie {mois:02d}/{an}",
                          [("641000", "", brut_c), ("645000", "", patronal), ("421000", "", -net), ("431000", "", -(brut_c - net + patronal))])
            G[soc].ecrire("BQ", fdm, f"VIR-PAIE{mois:02d}", "Virement des salaires", [("421000", "", net), ("512000", "", -net)])
            reglements.append((date(an, mois, 15) + timedelta(days=31), soc, "431000", "", brut_c - net + patronal, f"URSSAF{mois:02d}"))
            G[soc].ecrire("OD", fdm, f"AMORT{mois:02d}", "Dotation aux amortissements", [("681120", "", c(amort)), (cpt_amort, "", -c(amort))])
            frais = c(R.choice([38.5, 42.0, 45.9]))
            G[soc].ecrire("BQ", fdm - timedelta(days=2), f"FRAIS{mois:02d}", "Frais de tenue de compte", [("627000", "", frais), ("512000", "", -frais)])

        # règlements échus dans le mois
        debut = date(an, mois, 1)
        for r in [r for r in reglements if debut <= r[0] <= fdm]:
            dt, soc, cpt, aux, mt, piece = r
            sens = 1 if cpt == "411000" else -1
            G[soc].ecrire("BQ", dt, piece, ("Encaissement " if sens > 0 else "Règlement ") + (tiers(aux) if aux else "URSSAF"),
                          [("512000", "", sens * mt), (cpt, aux, -sens * mt)])
        reglements = [r for r in reglements if r[0] > fdm or r[0] < debut]

        if mois == mois_clos:  # un vrai événement du mois : réparation de l'entrepôt (le contrôleur devra la commenter)
            ttc = facture_achat("M", "F030", c(48_000), "615000", f"AM615X{mois:02d}", "Réparation exceptionnelle de l'entrepôt", date(an, mois, 18))

        # TVA du mois (liquidée en fin de mois, payée le 20 du mois suivant)
        for soc, compta in G.items():
            col = ded = 0
            for e in compta.ecritures:
                if e["d"].year == an and e["d"].month == mois and e["jr"] != "OD":
                    for cpt, _, m in e["lignes"]:
                        col += -m if cpt == "445710" else 0
                        ded += m if cpt == "445660" else 0
            compta.ecrire("OD", fdm, f"TVA{mois:02d}", f"Déclaration de TVA {mois:02d}/{an}",
                          [("445710", "", col), ("445660", "", -ded), ("445510", "", ded - col)])
            if col > ded:
                reglements.append((date(an, mois, 20) + timedelta(days=31), soc, "445510", "", col - ded, f"TVA{mois:02d}"))
    return G


def ecrire_fec(compta, fichier, an, mois_clos):
    with open(fichier, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="|", lineterminator="\r\n")
        w.writerow(COLONNES_FEC)
        numeros = {}
        for e in sorted(compta.ecritures, key=lambda e: (e["d"] if isinstance(e["d"], date) else date(an, mois_clos, 15),
                                                          e["jr"] != "AN", int(e["num"][2:]))):
            numeros[e["jr"]] = numeros.get(e["jr"], 0) + 1  # numérotation continue et chronologique par journal
            num = f"{e['jr']}{numeros[e['jr']]:06d}"
            for cpt, aux, m in e["lignes"]:
                d = e["d"] if isinstance(e["d"], str) else e["d"].strftime("%Y%m%d")
                w.writerow([e["jr"], JOURNAUX[e["jr"]], num, d, cpt, PLAN.get(cpt, ("Compte divers",))[0], aux,
                            tiers(aux) if aux else "", e["piece"], d, e["lib"],
                            f"{max(m, 0) / 100:.2f}".replace(".", ","), f"{max(-m, 0) / 100:.2f}".replace(".", ","),
                            "", "", fin_de_mois(an, mois_clos).strftime("%Y%m%d"), "", ""])


def ecrire_releve(compta, fichier, an, mois):
    """Relevé bancaire du mois tel que la banque l'envoie : solde d'ouverture, mouvements, solde de clôture."""
    debut, fin = date(an, mois, 1), fin_de_mois(an, mois)
    ouverture = sum(m for e in compta.ecritures if e["d"] < debut for cpt, _, m in e["lignes"] if cpt == "512000")
    mvts = [(e["d"], e["lib"], m) for e in compta.ecritures if debut <= e["d"] <= fin for cpt, _, m in e["lignes"] if cpt == "512000"]
    with open(fichier, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["date", "libelle", "montant"])
        w.writerow([debut.strftime("%Y-%m-%d"), "SOLDE D'OUVERTURE", f"{ouverture / 100:.2f}"])
        for d, lib, m in sorted(mvts, key=lambda x: x[0]):
            w.writerow([d.strftime("%Y-%m-%d"), lib.upper(), f"{m / 100:.2f}"])
        w.writerow([fin.strftime("%Y-%m-%d"), "SOLDE DE CLOTURE", f"{(ouverture + sum(m for _, _, m in mvts)) / 100:.2f}"])


def injecter(G, an, mois):
    """Les 8 anomalies du catalogue, toutes dans le mois clôturé (+ la ligne C8 : événement réel, présent aussi dans le jeu propre)."""
    du_mois = lambda soc, jr: [e for e in G[soc].ecritures if e["jr"] == jr and isinstance(e["d"], date) and e["d"].month == mois]
    cat = []
    # C1 : date au mauvais format (saisie manuelle importée)
    e = du_mois("B", "VE")[3]; e["d"] = e["d"].strftime("%d/%m/%Y")
    cat.append(("C1", "B", e["piece"], "date d'écriture au format JJ/MM/AAAA"))
    # C2 : écriture déséquilibrée (TVA ressaisie à la main)
    e = du_mois("M", "VE")[7]; e["lignes"] = [(cpt, aux, m - 1240 if cpt == "445710" else m) for cpt, aux, m in e["lignes"]]
    cat.append(("C2", "M", e["piece"], "TVA collectée majorée de 12,40 € : écriture déséquilibrée"))
    # C3 : compte absent du plan de comptes du groupe
    G["A"].ecrire("AC", date(an, mois, 12), f"AA628{mois:02d}", "Cotisation syndicale", [("628800", "", c(850)), ("401000", "F150", -c(850))])
    cat.append(("C3", "A", f"AA628{mois:02d}", "compte 628800 absent du plan de comptes"))
    # C4 : écriture datée après la fin du mois clôturé
    G["B"].ecrire("VE", fin_de_mois(an, mois) + timedelta(days=2), f"FB{mois + 1:02d}001", "Facture Client C205",
                  [("411000", "C205", c(3_600)), ("706000", "", -c(3_000)), ("445710", "", -c(600))])
    cat.append(("C4", "B", f"FB{mois + 1:02d}001", "facture du mois suivant saisie dans la période"))
    # C5 : facture d'achat saisie deux fois
    e = copy.deepcopy(du_mois("M", "AC")[5]); G["M"].num += 1; e["num"] = f"AC{G['M'].num:06d}"; G["M"].ecritures.append(e)
    cat.append(("C5", "M", e["piece"], "facture fournisseur saisie deux fois"))
    # C6 : frais bancaires du relevé non comptabilisés
    e = [x for x in du_mois("A", "BQ") if x["piece"].startswith("FRAIS")][0]; G["A"].ecritures.remove(e)
    cat.append(("C6", "A", e["piece"], "frais de tenue de compte du relevé non comptabilisés"))
    # C7 : frais de siège comptabilisés chez B pour 4 200 € au lieu de 4 800 €
    e = [x for x in du_mois("B", "AC") if x["piece"].startswith("FS-")][0]
    e["lignes"] = [(cpt, aux, int(round(m * 4_200 / 4_800))) for cpt, aux, m in e["lignes"]]
    cat.append(("C7", "B", e["piece"], "frais de siège comptabilisés 4 200 € HT au lieu de 4 800 €"))
    # C7 : facture de transport de A non comptabilisée chez M
    e = [x for x in du_mois("M", "AC") if x["piece"].startswith("FA-GRP")][0]; G["M"].ecritures.remove(e)
    cat.append(("C7", "M", e["piece"], "facture de transport de Démo Logistique non comptabilisée"))
    # C8 : la réparation exceptionnelle (dans les deux jeux, ce n'est pas une erreur) doit ressortir comme écart à commenter
    cat.append(("C8", "M", f"AM615X{mois:02d}", "réparation exceptionnelle de 48 000 € (aussi dans le jeu propre) : variation à commenter"))
    return cat


def main():
    an, mois = map(int, (sys.argv[1] if len(sys.argv) > 1 else "2026-11").split("-"))
    propre = generer(an, mois)
    sale = copy.deepcopy(propre)
    catalogue = injecter(sale, an, mois)
    for nom, G in (("propre", propre), ("anomalies", sale)):
        depot = ICI / "data" / nom / "depot"
        depot.mkdir(parents=True, exist_ok=True)
        for k, compta in G.items():
            siren = SOCIETES[k][1]
            ecrire_fec(compta, depot / f"{siren}FEC{fin_de_mois(an, mois):%Y%m%d}.txt", an, mois)
            ecrire_releve(propre[k], depot / f"releve_{siren}_{an}{mois:02d}.csv", an, mois)  # la banque, elle, ne se trompe pas
        print(nom, {k: sum(len(e["lignes"]) for e in g.ecritures) for k, g in G.items()}, "lignes")
    with open(ICI / "data" / "anomalies" / "catalogue.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["controle_attendu", "societe", "piece", "description"])
        w.writerows(catalogue)
    print(len(catalogue) - 1, "anomalies injectées + 1 événement réel à commenter")


if __name__ == "__main__":
    main()
