# Recette et mesure du gain

Critères du [cahier des charges](CAHIER_DES_CHARGES.md) §9, rejoués par `tests/test_recette.py` (CI) et par chaque
clôture (`cloture/cloturer.py`).

## 1. Aucune fausse alerte sur un mois propre

24 contrôles (8 × 3 sociétés) sur novembre 2026 : **23 conformes, 0 en échec, 1 à surveiller**. Cette alerte est
la bonne : une réparation de 48 000 € de l'entrepôt fait bondir le compte 615000 de Démo Distribution
(3 000 € en octobre, 51 323 € en novembre). Ce n'est pas une erreur, c'est un écart que le contrôleur doit commenter.

## 2. Chaque anomalie injectée est détectée

| Anomalie injectée (novembre) | Société | Contrôle attendu | Détectée |
|---|---|---|---|
| Date d'écriture au format JJ/MM/AAAA | B | C1 Format FEC | ✅ 3 lignes illisibles |
| TVA ressaisie à la main, +12,40 € | M | C2 Équilibre | ✅ écart 12,40 € |
| Compte 628800 absent du plan | A | C3 Plan de comptes | ✅ |
| Facture de décembre saisie en novembre | B | C4 Période | ✅ |
| Facture fournisseur saisie deux fois | M | C5 Doublons | ✅ à surveiller |
| Frais bancaires du relevé non comptabilisés | A | C6 Rapprochement | ✅ écart 45,90 €, mouvement isolé |
| Frais de siège : 4 200 € au lieu de 4 800 € | B | C7 Réciprocité | ✅ écart 600 € (et 720 € TTC sur les tiers) |
| Facture de transport de A non comptabilisée chez M | M | C7 Réciprocité | ✅ écart 65 354,58 € |
| Réparation exceptionnelle (événement réel) | M | C8 Revue analytique | ✅ à surveiller |

La clôture s'arrête (code 2) et produit le [rapport d'anomalies](../exemples/rapport_anomalies_2026-11.xlsx) :
un onglet de synthèse et un onglet par contrôle en défaut, avec les lignes en cause.

## 3. Consolidation juste au centime

| Vérification | Résultat |
|---|---|
| Power Query contre recalcul Python, 14 rubriques, mois et cumul | **0,00 € d'écart** |
| Éliminations : somme de chaque paire intragroupe | 0,00 € pour les 10 paires |
| Bilan consolidé au 30/11/2026 | actif = passif = 4 432 891,94 € |
| Résultat du compte de résultat = résultat au bilan | 1 102 066,02 € |

## 4. Gain de temps

| Étape | Avant (manuel, estimé) | Après |
|---|---|---|
| Collecter les FEC, relancer | 0,5 j + relances | robot : dépôt vérifié, retardataires journalisés |
| Contrôler les balances | 1 j, non tracé | **8 contrôles × 3 sociétés, tracés** |
| Pointer l'intragroupe | 1 j | 10 paires comparées automatiquement |
| Consolider | 0,5 j, copier-coller | Power Query + recalcul indépendant |
| Construire le pack | 1 j | pack Excel + PDF |
| **Travail du contrôleur** | **4 jours** | **≈ 0,5 jour** : commenter les écarts, valider |
| **Chaîne automatique** | | **20 à 30 secondes** (mesuré, 3 FEC de 1 400 à 5 400 lignes) |
| Pack livré | J+8 | J+1 si tout est conforme ; J+2 ou J+3 s'il faut faire corriger |
| Robot Power Automate Desktop | | flux complet testé le 07/12/2026 : code 0, pack prêt en 34 s |

Seuls les temps de la chaîne automatique sont mesurés. Les durées « avant » sont des estimations courantes pour
un groupe de cette taille, et la demi-journée « après » une estimation du temps de commentaire : je ne présente
pas un gain de « 4 jours » comme une mesure.
