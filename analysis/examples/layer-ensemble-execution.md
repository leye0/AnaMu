# Ensemble de couches : la concurrence n'est pas la somme des couples

## Exécution et contrat

Même deux MIDI originaux contrôlés par empreinte que dans [l'exécution directionnelle](layer-exposure-execution.md), mais toutes leurs couches pitchées sont retenues : 136 attaques AR-201 et 120 OCWPR-366. Aucun ajout de note. Les configurations `layer-ensemble-jazz.json` (blob local c8d1a91253eee232ecd902f225a130d6ee38adef) et `layer-ensemble-doubling.json` (671d390ba10deba8fea6aae7b9b434355c720f07) reprennent les trois hypothèses full, quiet, H1 et le seuil d'une unité ERB-rate. Basse et violoncelle rejoignent le périmètre avec le même profil mathématique. Le lecteur et le noyau spectral originaux exacts sont ceux de l'exécution intégrée précédente, avec les nouveaux fichiers `layer_exposure.py` (95e2a7513181c623645be1d8251cf20d4a71cf39) et `spectral_voicing.py` (46f19a8cc9e92dad3d3c366f24ce9124bbe3b4d3) effectivement exécutés en Python. Deux rapports JSON stricts de 7451062 et 3567112 octets. 80 et 168 trames directionnelles d'ensemble par scénario. L'adaptateur local knowledge ne compile pas le corpus. Aucun audio, génération, écoute, test ou modification de cours.

Pour chaque composante cible p, les masses q des voisins de tous les concurrents déclarés sont réunies avant l'application de q/(p+q). L'indice conjoint est calculé sur les ticks mesurables de la cible, y compris les instants sans concurrent. Un retrait conditionnel ne retire que les composantes du concurrent, sur les mêmes dates et avec le même dénominateur de masse cible. Les baisses de couverture et d'indice ne sont pas des parts additives : une même région peut être couverte par plusieurs couches, et q/(p+q) n'est pas linéaire. Une affectation manquante pour un concurrent actif bloque le modèle conjoint, même si certains couples demeurent calculables. Les résultats ne sont pas des puissances acoustiques ni des seuils perceptifs.

## Grille jazz : invariance globale, redistribution locale

La cible est le sax ténor (2/1), avec tous les autres pupitres : basse 1/0, piano 3/2, trombone 4/3, trompettes 5/4 et 6/5. Deux blocs de 7680 ticks, 5920 ticks de cible par bloc.

| Scénario | Couverture A | Couverture B | Indice conjoint A | Indice conjoint B |
|---|---:|---:|---:|---:|
| full | 0,971186 | 0,971186 | 0,578709 | 0,578709 |
| quiet (piano gain 0,1) | 0,971186 | 0,971186 | 0,133610 | 0,572560 |
| H1 piano seul | 0,742193 | 0,971177 | 0,284033 | 0,574874 |

Sous profils identiques, la redistribution écrite conserve le résultat global du modèle de la cible, alors même que les couples sax/piano et sax/trompette changent fortement (cf. étude précédente). Le modèle révèle l'invariance et les changements d'attribution sur la même matière, pas une invariance de perception. Les ablations du piano font apparaître l'effet conditionnel de son affectation.

| Couche retirée du modèle full | Baisse de couverture A / B | Baisse d'indice A / B | Coactivité A / B (ticks) |
|---|---:|---:|---:|
| Basse | 0,011845 / 0,011845 | 0,032386 / 0,032386 | 5240 / 5240 |
| Piano | 0,263794 / 0,000009 | 0,456806 / 0,006263 | 5680 / 290 |
| Trombone | 0 / 0,002900 | 0,001335 / 0,023852 | 290 / 5680 |
| Trompette 1 | 0 / 0,002900 | 0,002298 / 0,074300 | 290 / 5680 |
| Trompette 2 | 0 / 0,001636 | 0,001660 / 0,223556 | 290 / 5680 |

La baisse d'indice du retrait du piano domine en A ; en B c'est la trompette 2 parmi les retraits examinés. Le rôle écrit et l'indice conjoint ne sont pas synonymes : en B, certaines composantes sont couvertes par plusieurs concurrents et l'ablation d'un seul en retire peu. On ne peut pas additionner les baisses pour attribuer le résultat à cent pour cent.

## Doublure : un soutien peut modifier la concurrence sans ajouter de couverture unique

Cibles clarinette et flûte séparément, avec l'autre ligne et le violoncelle comme concurrents. Scénario full :

| Cible | Couverture A / B / retour A | Indice A / B / retour A |
|---|---:|---:|
| Clarinette | 0,616633 / 0,850564 / 0,616633 | 0,085218 / 0,181548 / 0,085218 |
| Flûte | 0,974680 / 0,856660 / 0,974680 | 0,052707 / 0,141139 / 0,052707 |

Dans la doublure A, retirer le violoncelle du modèle de la flûte ne réduit pas sa couverture (0,974680 reste couvert par la clarinette) mais réduit son indice de 0,049391. Ce résultat associe la ligne doublée à son contexte d'accompagnement sans confondre les rôles. Avec le gain flûte à 0,1, son indice conjoint passe à 0,439319 en A et 0,673938 en B, tandis que la clarinette donne 0,084022 et 0,087715. Le retour rétablit exactement les valeurs initiales à la précision affichée.

## Réemploi

Un projet d'orchestration peut évaluer une ligne déclarée contre l'ensemble puis comparer les effets marginaux de réaffectations, registres ou niveaux, sans supprimer de notes dans le morceau ni générer de rendu. Il faut encore relier le modèle à des preuves de spectres isolés, enveloppes temporelles, spatialisation, écoute et modèles perceptifs validés ; ni masquage ni fusion ni saillance entendue ne sont inférés.
