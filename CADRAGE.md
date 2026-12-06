# Projet 32 : automatiser la clôture mensuelle d'un petit groupe

## Question métier

Chaque début de mois, le contrôleur de gestion d'un groupe de trois sociétés passe plusieurs jours à
la même routine : il récupère les écritures de chaque filiale, vérifie qu'elles tiennent debout,
rapproche les flux entre sociétés du groupe, consolide, puis envoie le reporting à la direction.
**Qu'est-ce qui, dans cette routine, peut être automatisé sans perdre le contrôle ? Et combien de
temps cela rend-il au contrôleur, à fiabilité au moins égale ?**

## Le groupe (fictif, déclaré comme tel)

Aucun groupe ne publie ses écritures mensuelles : les comptes déposés sont annuels et agrégés. Les
données sont donc générées, mais **au format réel** : le FEC (Fichier des Écritures Comptables,
article A47 A-1 du Livre des procédures fiscales, 18 colonnes), celui que toute société française doit
pouvoir produire pour l'administration fiscale.

- **Mère** : société de distribution (Lille) ; **Filiale A** : logistique ; **Filiale B** : services.
- Flux intragroupe : la mère achète du transport à A, refacture des frais de siège à A et B, prête à B.
- 12 mois d'écritures (ventes, achats, paie, banque, immobilisations, OD), plan comptable général.
- **Anomalies injectées et listées à part**, pour que la recette prouve que les contrôles les trouvent :
  écriture déséquilibrée, compte hors plan, facture intragroupe comptabilisée d'un seul côté ou à un
  montant différent, doublon, écriture datée hors période, mouvement bancaire non rapproché.

## Chaîne

| Étape | Outil | Ce qu'elle fait |
|---|---|---|
| 1. Récupérer | **Power Automate Desktop** (RPA, gratuit sous Windows) | surveille le dossier de dépôt, attend les 3 FEC, lance la suite, envoie le pack |
| 2. Contrôler | Python | 8 contrôles chiffrés (balance équilibrée, comptes au plan, période, doublons, rapprochement bancaire, intragroupe…), chacun bloquant ou à surveiller |
| 3. Consolider | Excel + Power Query | agrège les 3 balances, élimine l'intragroupe, compte de résultat et bilan consolidés |
| 4. Suivre | Excel | check-list de clôture : chaque étape, son responsable, son statut, son horodatage |
| 5. Restituer | Excel → PDF | pack de clôture : résultat du mois, écarts au mois précédent, contrôles, points ouverts |

## Livrables métier (faits AVANT l'automatisation)

1. **Cartographie BPMN de la clôture actuelle** (manuelle) : qui fait quoi, dans quel ordre, où ça bloque.
2. **Cahier des charges** de l'automatisation : périmètre, règles de gestion, contrôles, ce qui reste humain.
3. **BPMN de la clôture cible**, puis **recette** : chaque anomalie injectée est-elle détectée, la
   consolidation est-elle juste au centime (recalcul indépendant) ?
4. **Mesure du gain** : durée de la clôture avant / après, étape par étape (estimée pour l'avant, mesurée
   pour l'après), sans gonfler le chiffre.

## Hors périmètre

Pas de vraie comptabilité (pas de logiciel comptable), pas de devises, pas d'intérêts minoritaires
(filiales détenues à 100 %), pas d'envoi réel de mail à un tiers (le pack part vers ma propre boîte).

## Étapes

1. BPMN de l'existant + cahier des charges
2. Générateur FEC du groupe + catalogue d'anomalies
3. Contrôles Python + tests (chaque anomalie détectée, aucune fausse alerte sur un mois propre)
4. Consolidation Power Query + éliminations + recalcul indépendant
5. Check-list et pack de clôture (Excel → PDF)
6. Flux Power Automate Desktop (exporté en texte dans le dépôt, capture d'écran)
7. BPMN cible, recette, mesure du gain, README, CI, publication

Mots-clés gagnés : RPA / Power Automate, clôture comptable, consolidation, éliminations intragroupe,
contrôle interne, FEC, BPMN, cahier des charges, recette.
