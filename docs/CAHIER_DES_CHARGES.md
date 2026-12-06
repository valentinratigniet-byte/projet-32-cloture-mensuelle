# Cahier des charges : automatisation de la clôture mensuelle du Groupe Démo

*Rédigé avant toute automatisation, à partir de la cartographie de la clôture actuelle
([BPMN](../bpmn/cloture_actuelle.png)). Le groupe et ses données sont fictifs.*

## 1. Contexte

Le Groupe Démo compte trois sociétés françaises, détenues à 100 % par la mère et créées par elle :

| Code | Société | Activité | Flux avec le groupe |
|---|---|---|---|
| M | Démo Distribution (mère, Lille) | négoce | achète le transport à A ; refacture des frais de siège à A et B ; prête à B |
| A | Démo Logistique | transport | facture le transport à M ; paie des frais de siège à M |
| B | Démo Services | services | paie des frais de siège à M ; rembourse le prêt de M et en paie les intérêts |

Exercice civil. Chaque société tient sa comptabilité et produit son **FEC** (Fichier des Écritures
Comptables, article A47 A-1 du Livre des procédures fiscales) : du 1er janvier à la fin du mois clôturé.

## 2. Constat (clôture actuelle)

| Étape | Qui | Durée | Problème |
|---|---|---|---|
| Collecter les 3 FEC | contrôleur | 0,5 j + relances | FEC envoyés par mail, à des heures variables |
| Contrôler les balances | contrôleur | 1 j | contrôles à l'œil dans Excel, non tracés ; ce qui n'est pas vérifié ne se voit pas |
| Pointer l'intragroupe | contrôleur | 1 j | pointage ligne à ligne ; un écart oblige à arbitrer avec deux sociétés |
| Consolider | contrôleur | 0,5 j | copier-coller de balances : risque d'erreur à chaque mois |
| Construire le pack | contrôleur | 1 j | mise en forme refaite à la main |

Soit **4 jours de travail** du contrôleur, une clôture livrée à **J+8**, et aucune trace de ce qui a été contrôlé.
Ces durées sont des estimations courantes pour un groupe de cette taille, pas des mesures.

## 3. Objectifs

1. Livrer le pack de clôture à **J+3** au plus tard.
2. **Tracer** chaque contrôle : règle, résultat, lignes en cause, horodatage.
3. Une consolidation **juste au centime**, vérifiée par un second calcul indépendant.
4. Rendre au contrôleur le temps de l'**analyse** : il commente les écarts, il ne les cherche plus.

## 4. Périmètre

**Dans le périmètre** : collecte des FEC, contrôles, rapprochement bancaire, réciprocité intragroupe,
consolidation (intégration globale, éliminations), compte de résultat et bilan consolidés, check-list, pack PDF.

**Hors périmètre** : la saisie comptable, les devises, les intérêts minoritaires (filiales à 100 %),
l'écart d'acquisition (filiales créées par la mère : les titres égalent le capital), les impôts différés,
l'envoi du pack à des tiers.

## 5. Règles de gestion

| N° | Règle |
|---|---|
| RG1 | Une société « a déposé » quand un fichier `<SIREN>FEC<AAAAMMJJ>.txt` du mois est dans le dossier de dépôt. |
| RG2 | La clôture démarre à J+1, 8 h. Une société manquante est relancée ; la suite attend les 3 FEC. |
| RG3 | Un contrôle **bloquant** en échec arrête la consolidation et produit un rapport d'anomalies. Un contrôle **à surveiller** n'arrête rien, il apparaît dans le pack. |
| RG4 | Les opérations intragroupe sont passées dans des sous-comptes dédiés (table §7), un par société partenaire quand il y en a plusieurs, ou sur un compte de tiers dont le code auxiliaire est une société du groupe (GRPM, GRPA, GRPB). |
| RG5 | Éliminations : chaque paire réciproque est éliminée ; les titres de participation de M sont éliminés contre le capital de A et B. |
| RG6 | Le pack présente le mois et le cumul de l'exercice, comparés au mois précédent. Toute variation de plus de 30 % **et** de plus de 10 000 € sur un poste demande un commentaire du contrôleur. |
| RG7 | Le contrôleur valide la clôture : rien ne part à la direction sans sa validation (le robot prépare, il ne publie pas). |

## 6. Contrôles

| N° | Contrôle | Règle | Nature |
|---|---|---|---|
| C1 | Format FEC | 18 colonnes de l'article A47 A-1, dates AAAAMMJJ, montants numériques | bloquant |
| C2 | Équilibre | chaque écriture : total débit = total crédit | bloquant |
| C3 | Plan de comptes | chaque compte existe dans le plan de comptes du groupe | bloquant |
| C4 | Période | chaque date d'écriture est dans l'exercice, au plus tard le dernier jour du mois clôturé | bloquant |
| C5 | Doublons | même journal, date, pièce, compte, montant et libellé : ligne saisie deux fois | à surveiller |
| C6 | Rapprochement bancaire | solde du compte 512 en fin de mois = solde du relevé bancaire | bloquant si l'écart dépasse 1 € |
| C7 | Réciprocité intragroupe | pour chaque paire, le montant d'une société = celui de sa contrepartie | bloquant si l'écart dépasse 1 € |
| C8 | Revue analytique | variation d'un poste du compte de résultat (RG6) | à surveiller |

## 7. Paires intragroupe

| Opération | Chez le vendeur / prêteur | Chez l'acheteur / emprunteur |
|---|---|---|
| Transport (A → M) | 706200 Prestations de transport groupe (A) | 624100 Transports groupe (M) |
| Frais de siège (M → A, B) | 706410 / 706420 Frais de siège refacturés à A / à B (M) | 622600 Frais de siège groupe (A, B) |
| Prêt (M → B) | 274100 Prêt groupe (M) | 168100 Emprunt groupe (B) |
| Intérêts (B → M) | 762100 Intérêts prêt groupe (M) | 661100 Intérêts emprunt groupe (B) |
| Créances / dettes | 411 auxiliaire « société du groupe » | 401 auxiliaire « société du groupe » |
| Titres / capital | 261100 / 261200 Titres de participation de A / de B (M) | 101300 Capital (A, B) |

## 8. Exigences

| N° | Exigence |
|---|---|
| E1 | Un robot (Power Automate Desktop) déclenche la chaîne, vérifie les dépôts et relance les retardataires. |
| E2 | Les contrôles produisent un rapport : contrôle, société, lignes en cause, montant. |
| E3 | La consolidation est faite dans Excel avec Power Query (lisible et modifiable par un contrôleur, sans code). |
| E4 | Un second calcul, indépendant (Python), refait la consolidation : tout écart de plus de 0,01 € arrête la clôture. |
| E5 | Une check-list horodate chaque étape et son statut. |
| E6 | Le pack (PDF) contient : synthèse, compte de résultat et bilan consolidés, contrôles, écarts à commenter. |
| E7 | Toute la chaîne se relance sans effet de bord sur un mois déjà clôturé. |

## 9. Recette (critères d'acceptation)

1. Sur un mois **propre**, les 8 contrôles passent : **aucune fausse alerte**.
2. Sur un mois où des anomalies ont été **injectées et listées à part**, chacune est détectée par le contrôle
   attendu, avec la bonne société.
3. La consolidation Power Query et le recalcul Python concordent **au centime**.
4. Le bilan consolidé est équilibré ; le résultat du compte de résultat égale celui du bilan.
5. La durée de bout en bout est mesurée et comparée à la clôture actuelle.

## 10. Ce qui reste humain

L'analyse des écarts, les commentaires, la correction des anomalies (dans la comptabilité de la société,
jamais dans le pack) et la validation finale.
