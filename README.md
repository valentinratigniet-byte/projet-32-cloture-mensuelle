# Automatiser la clôture mensuelle d'un groupe, sans perdre le contrôle

[![CI](https://github.com/valentinratigniet-byte/projet-32-cloture-mensuelle/actions/workflows/ci.yml/badge.svg)](https://github.com/valentinratigniet-byte/projet-32-cloture-mensuelle/actions/workflows/ci.yml)
![Power Automate Desktop](https://img.shields.io/badge/RPA-Power%20Automate%20Desktop-0066FF) ![Power Query](https://img.shields.io/badge/Excel-Power%20Query-217346) ![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB) ![BPMN 2.0](https://img.shields.io/badge/BPMN-2.0-555) ![Licence MIT](https://img.shields.io/badge/licence-MIT-555)

**Livrables : [cahier des charges](docs/CAHIER_DES_CHARGES.md) · [BPMN actuel](bpmn/cloture_actuelle.png) et
[cible](bpmn/cloture_cible.png) · [recette](docs/RECETTE.md) · [pack de clôture (PDF)](exemples/pack_cloture_2026-11.pdf)
· [rapport d'anomalies](exemples/rapport_anomalies_2026-11.xlsx)** · groupe et données fictifs, au format FEC réel

Chaque début de mois, le contrôleur de gestion d'un petit groupe passe quatre jours à la même routine : récupérer
les écritures des sociétés, vérifier qu'elles tiennent debout, pointer les flux entre sociétés du groupe,
consolider, mettre en forme. Ce projet automatise cette routine **sans retirer au contrôleur ce qui relève de son
jugement**. J'ai d'abord cartographié la clôture actuelle et écrit le cahier des charges ; l'automatisation n'est venue
qu'ensuite, et la recette vérifie qu'elle tient ses promesses.

## Résultat

| | Avant (estimé) | Après |
|---|---|---|
| Travail du contrôleur | 4 jours | ≈ 0,5 jour : commenter les écarts et valider |
| Chaîne automatique | | **20 à 30 s** (mesuré) |
| Pack livré | J+8 | J+1 à J+3 |
| Contrôles tracés | aucun | **8 contrôles × 3 sociétés**, chacun avec ses lignes en cause |
| Consolidation | copier-coller | Power Query, **identique au centime** à un second calcul indépendant |

Recette : sur un mois propre, **aucune fausse alerte**. Sur un mois où 8 anomalies ont été glissées exprès (écriture
déséquilibrée, doublon, facture de groupe enregistrée d'un seul côté, frais bancaires oubliés…), **toutes sont
détectées** par le contrôle attendu, et la clôture s'arrête avec un rapport d'anomalies. Seule la durée de la
chaîne est mesurée ; les durées « avant » sont des estimations, et le README ne les présente pas autrement
([détail](docs/RECETTE.md)).

![Synthèse du pack de clôture](docs/pack_synthese.png)

## Démarche

**1. Cartographier l'existant avant d'automatiser.** La clôture manuelle en BPMN 2.0 : trois acteurs, trois
boucles de reprise (relances, corrections, arbitrage intragroupe), et la durée de chaque étape. C'est elle qui
montre où va le temps : pointer et vérifier, pas calculer.

![Clôture actuelle](bpmn/cloture_actuelle.png)

**2. Écrire le cahier des charges.** Périmètre, 7 règles de gestion, 8 contrôles (6 bloquants, 2 à surveiller),
la table des paires intragroupe, les exigences et les critères de recette. Il fixe aussi ce qui **reste humain** :
analyser, commenter, faire corriger dans la comptabilité de la société (jamais dans le pack), valider. Le robot
prépare, il ne publie pas.

**3. Des données fictives, mais au format réel.** Aucun groupe ne publie ses écritures mensuelles. Le générateur
produit donc trois **FEC** (Fichier des Écritures Comptables, le format que toute société française doit pouvoir
remettre à l'administration fiscale : 18 colonnes, article A47 A-1 du LPF) : 8 200 lignes de janvier à novembre,
avec à-nouveaux, ventes, achats, paie, TVA, banque et flux de groupe (transport, frais de siège, prêt). S'y
ajoutent les relevés bancaires. Deux jeux : l'un propre, l'autre avec 8 anomalies listées dans un
[catalogue](data/anomalies/catalogue.csv), pour que la recette prouve quelque chose.

**4. Contrôler.** Format, équilibre de chaque écriture, plan de comptes, période, doublons, rapprochement bancaire
mouvement par mouvement, réciprocité des 10 paires intragroupe, revue analytique (variation de plus de 30 % **et**
de plus de 10 000 €). Chaque contrôle donne, par société, un statut, un constat en une phrase et les lignes en cause.

**5. Consolider dans l'outil du contrôleur.** La consolidation est faite dans Excel avec **Power Query**
([requêtes M](excel/requetes)) : lecture des FEC du dossier, balance par compte, éliminations intragroupe,
agrégation en compte de résultat et bilan. Un contrôleur peut la lire et la modifier sans écrire de code. Un
**second calcul**, en Python et en centimes entiers, refait tout : un centime d'écart arrête la clôture.

**6. Restituer.** Le pack ([PDF](exemples/pack_cloture_2026-11.pdf), [Excel](exemples/pack_cloture_2026-11.xlsx))
contient la synthèse, le compte de résultat et le bilan consolidés (mois, mois précédent, cumul), les contrôles,
les écarts à commenter, avec une colonne vide pour le contrôleur, et la check-list horodatée.

**7. Confier l'enchaînement au robot.** [Power Automate Desktop](robot/flux_cloture.txt) (RPA, gratuit sous
Windows) calcule la période, attend les 3 FEC en journalisant les retardataires, lance la chaîne et réagit à son
code de sortie : pack prêt, contrôle bloquant (avec le chemin du rapport d'anomalies) ou arrêt.
Testé de bout en bout dans Power Automate Desktop 2.74 le 07/12/2026 : le robot trouve les 3 FEC, lance la chaîne,
qui rend le code 0, et écrit dans son journal « PACK PRÊT en 34 s ».

![Le flux dans Power Automate Desktop](docs/robot_power_automate.png)

![Message de fin du robot](docs/robot_message.png)

![Clôture cible](bpmn/cloture_cible.png)

## Structure

```
bpmn/        clôture actuelle et cible en BPMN 2.0 (XML ouvrable dans bpmn.io / Camunda Modeler), rendus PNG et SVG
docs/        cahier des charges, recette et mesure du gain
cloture/     référentiel (plan de comptes, paires, seuils), générateur de FEC, 8 contrôles,
             recalcul de la consolidation, chaîne complète (cloturer.py)
excel/       classeur de consolidation Power Query et le script qui le construit ; requêtes M en clair
robot/       flux Power Automate Desktop (texte à coller dans le concepteur) et son lanceur
data/        FEC et relevés bancaires : jeu propre, jeu avec anomalies et leur catalogue
exemples/    pack de clôture de novembre 2026, rapport d'anomalies, check-lists
tests/       recette rejouée par la CI
```

## Lancer

```bash
pip install -r requirements.txt
python cloture/generer.py 2026-11                              # FEC et relevés (déterministe)
python cloture/controles.py data/anomalies/depot 2026-11       # les 8 contrôles seuls
python cloture/cloturer.py data/propre/depot 2026-11           # chaîne complète (Excel requis) -> sortie/2026-11/
python tests/test_recette.py                                   # recette
```

Pour le robot : dans Power Automate Desktop, créer un flux vide, y coller [`robot/flux_cloture.txt`](robot/flux_cloture.txt)
et renseigner la variable `Racine`. Le texte suit la syntaxe que Power Automate Desktop exporte lui-même
(barres obliques inverses doublées). La commande commence par `call` : sans lui, `cmd` retire le premier et le dernier
guillemet de la ligne et le chemin du lanceur devient invalide.

## Limites

- Groupe fictif, filiales détenues à 100 % et créées par la mère : ni intérêts minoritaires, ni écart d'acquisition, ni devises.
- Les relances du robot sont journalisées, pas envoyées par mail (pas de messagerie de bureau sur la machine de démonstration).
- Le déclenchement à J+1 suppose le planificateur de tâches Windows ; la planification intégrée de Power Automate est payante.
