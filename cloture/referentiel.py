"""Référentiel du Groupe Démo (fictif) : sociétés, plan de comptes, rubriques consolidées, paires intragroupe, seuils.
Tout ce que le cahier des charges fixe (docs/CAHIER_DES_CHARGES.md) est ici, et nulle part ailleurs.
"""
SOCIETES = {  # code : (raison sociale, SIREN fictif)
    "M": ("Démo Distribution", "000000018"),
    "A": ("Démo Logistique", "000000026"),
    "B": ("Démo Services", "000000034"),
}
AUX_GROUPE = {f"GRP{c}": c for c in SOCIETES}  # code auxiliaire de tiers d'une société du groupe -> société

# compte : (libellé, rubrique). Rubriques du compte de résultat préfixées CR, du bilan BA (actif) ou BP (passif).
PLAN = {
    "101300": ("Capital souscrit appelé versé", "BP Capitaux propres"),
    "106800": ("Autres réserves", "BP Capitaux propres"),
    "164000": ("Emprunts auprès des établissements de crédit", "BP Emprunts"),
    "168100": ("Emprunt groupe", "BP Emprunts"),
    "215400": ("Matériel industriel", "BA Immobilisations"),
    "218200": ("Matériel de transport", "BA Immobilisations"),
    "261100": ("Titres de participation Démo Logistique", "BA Immobilisations"),
    "261200": ("Titres de participation Démo Services", "BA Immobilisations"),
    "274100": ("Prêt groupe", "BA Immobilisations"),
    "281540": ("Amortissements du matériel industriel", "BA Immobilisations"),
    "281820": ("Amortissements du matériel de transport", "BA Immobilisations"),
    "401000": ("Fournisseurs", "BP Dettes fournisseurs"),
    "411000": ("Clients", "BA Créances clients"),
    "421000": ("Personnel, rémunérations dues", "BP Dettes fiscales et sociales"),
    "431000": ("Sécurité sociale", "BP Dettes fiscales et sociales"),
    "445510": ("TVA à décaisser", "BP Dettes fiscales et sociales"),
    "445660": ("TVA déductible sur biens et services", "BA Autres créances"),
    "445710": ("TVA collectée", "BP Dettes fiscales et sociales"),
    "512000": ("Banque", "BA Trésorerie"),
    "607000": ("Achats de marchandises", "CR Achats consommés"),
    "613200": ("Locations immobilières", "CR Charges externes"),
    "615000": ("Entretien et réparations", "CR Charges externes"),
    "622600": ("Frais de siège groupe", "CR Charges externes"),
    "624100": ("Transports groupe", "CR Charges externes"),
    "624200": ("Transports sur ventes", "CR Charges externes"),
    "625100": ("Voyages et déplacements", "CR Charges externes"),
    "626000": ("Frais postaux et de télécommunications", "CR Charges externes"),
    "627000": ("Services bancaires", "CR Charges externes"),
    "641000": ("Rémunérations du personnel", "CR Charges de personnel"),
    "645000": ("Charges de sécurité sociale", "CR Charges de personnel"),
    "661100": ("Intérêts emprunt groupe", "CR Résultat financier"),
    "661160": ("Intérêts des emprunts bancaires", "CR Résultat financier"),
    "681120": ("Dotations aux amortissements", "CR Dotations aux amortissements"),
    "706000": ("Prestations de services", "CR Chiffre d'affaires"),
    "706200": ("Prestations de transport groupe", "CR Chiffre d'affaires"),
    "706410": ("Frais de siège refacturés à Démo Logistique", "CR Chiffre d'affaires"),
    "706420": ("Frais de siège refacturés à Démo Services", "CR Chiffre d'affaires"),
    "707000": ("Ventes de marchandises", "CR Chiffre d'affaires"),
    "762100": ("Intérêts prêt groupe", "CR Résultat financier"),
}
ORDRE_CR = ["CR Chiffre d'affaires", "CR Achats consommés", "CR Charges externes", "CR Charges de personnel",
            "CR Dotations aux amortissements", "CR Résultat financier"]
ORDRE_BILAN = ["BA Immobilisations", "BA Créances clients", "BA Autres créances", "BA Trésorerie",
               "BP Capitaux propres", "BP Emprunts", "BP Dettes fournisseurs", "BP Dettes fiscales et sociales"]

# Paires réciproques (C7, éliminations) : (libellé, (société, compte, aux ou None), (société, compte, aux ou None)).
# Le solde de la première branche doit être l'opposé exact de celui de la seconde.
PAIRES = [
    ("Transport A → M", ("A", "706200", None), ("M", "624100", None)),
    ("Frais de siège M → A", ("M", "706410", None), ("A", "622600", None)),
    ("Frais de siège M → B", ("M", "706420", None), ("B", "622600", None)),
    ("Prêt M → B", ("M", "274100", None), ("B", "168100", None)),
    ("Intérêts B → M", ("M", "762100", None), ("B", "661100", None)),
    ("Créance M sur A / dette de A", ("M", "411000", "GRPA"), ("A", "401000", "GRPM")),
    ("Créance A sur M / dette de M", ("A", "411000", "GRPM"), ("M", "401000", "GRPA")),
    ("Créance M sur B / dette de B", ("M", "411000", "GRPB"), ("B", "401000", "GRPM")),
    ("Titres A / capital de A", ("M", "261100", None), ("A", "101300", None)),
    ("Titres B / capital de B", ("M", "261200", None), ("B", "101300", None)),
]
TOLERANCE = 1.00          # C6, C7 : écart toléré en euros
SEUIL_VARIATION = (0.30, 10_000)  # C8 / RG6 : variation relative ET absolue
COLONNES_FEC = ["JournalCode", "JournalLib", "EcritureNum", "EcritureDate", "CompteNum", "CompteLib", "CompAuxNum",
                "CompAuxLib", "PieceRef", "PieceDate", "EcritureLib", "Debit", "Credit", "EcritureLet", "DateLet",
                "ValidDate", "Montantdevise", "Idevise"]
