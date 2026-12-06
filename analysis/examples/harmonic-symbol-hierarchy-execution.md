# D01 — Hiérarchie des symboles et comparaison aux arbres JHT

## Connaissances et architecture

Extension du savoir H26 (réduction et prolongation, appuis et découpages concurrents), H39 (formules jazz et substitutions) et H29 (convergence des représentations). Sources académiques : MUTH-528 Q2 et MUTH-151 Q1 pour les hiérarchies et la forme ; HR-112 et HR-211 pour les préparations et substitutions ; Harasim et al. (2020), [Jazz Harmony Treebank](https://github.com/DCMLab/JazzHarmonyTreebank), [DOI](https://doi.org/10.5281/zenodo.4245406). Le corpus JHT est consulté pour la recherche uniquement, selon les conditions CC BY-NC-SA 4.0, à la même révision vérifiée que le parcours H39 ; pas d'incorporation du corpus ou de code tiers.

Le module `harmonic_hierarchy.py` réutilise la relation de destination de dominante H39 sur les symboles interprétés. Une réduction binaire projective regroupe des étendues contiguës, conserve des têtes réellement déclarées, et compare les hypothèses de préparation, dominante ordinaire/substituée, prolongation à racine/qualité identiques, changement de qualité, départ vers dominante ou sous-dominante. La proximité est une préférence faible ; une jonction sans relation étayée est explicitement non résolue et pénalisée. Le faisceau est limité à trois têtes distinctes par étendue, 48 symboles par domaine. Une seule structure est gardée par tête à chaque étape ; ni exhaustivité, ni optimalité globale, ni probabilités calibrées ne sont revendiquées. La seconde politique conserve, parmi les possibilités calculées, une lecture finale dont la tête est le dernier symbole écrit. Elle ne remplace pas la lecture libre. Les identifiants de déclaration, étendues et distances restent explicites.

La route `score_notation_context` publie ces hypothèses sous `declared_harmonic_hierarchy`. Elle rapproche les candidats dominants des arrivées H26 si cible, mode et recouvrement temporel des deux déclarations sont compatibles. Cela n'établit ni identité des supports ni indépendance des preuves. La comparaison des coupes H26 aux scissions de tout niveau de l'arbre binaire est une observation de compatibilité des frontières de symboles, non une mesure d'accord hiérarchique (toutes les frontières de symboles apparaissent dans un arbre binaire complet). Le chemin reste utilisable pour évaluer des plans harmoniques proposés, sans générer de musique.

## Exécutions

[Run 47699304380](https://github.com/leye0/AnaMu/actions/runs/47699304380), commit `c0d34c006131728f49dd8483e4b8ffe16d6f90cc`, et [run 47699487359](https://github.com/leye0/AnaMu/actions/runs/47699487359), commit `48136a4b9e7aeee825c5b66f87024e7a81d6af94` : réussis, journaux lus. Le deuxième ajoute la politique terminale et le rapprochement H26. Les résultats antérieurs H25/H39 restent inchangés sur JHT. Sur les 26 partitions externes, 14 acceptées et 12 abstentions préexistantes ; 12 sources avec symboles ont produit 24 domaines hiérarchiques au total et 24 comparaisons de politique H26. Aucun rapprochement d'arrivée H26 avec les dominantes déclarées n'a été trouvé sur ces lead sheets, essentiellement mélodiques : la convergence positive avec le sonore n'est pas établie. Les deux systèmes sont reliés opérationnellement, mais il faut des partitions avec symboles ET accompagnement explicite.

### Comparaison indépendante des arbres complets

Le programme `jht_hierarchy.py` compare les arbres complets, pas les arbres ouverts. Les feuilles doivent coïncider exactement, dans l'ordre, avec un préfixe écrit de la grille ; la référence fixe donc le domaine de comparaison, pas les relations prédites. L'exécution n'est pas une validation de segmentation autonome. Les annotations ne sont pas utilisées pour apprendre les scores ou choisir les têtes. Parmi les 1 071 grilles acceptées par l'adaptateur JHT, 150 contiennent des arbres, soit 155 références. 118 arbres sont comparés (3 258 symboles) ; 37 abstentions : 19 alignements non exacts, 17 domaines non interprétés/discontinus, 1 arbre complet invalide. Les arbres ouverts, répétitions projetées, graphies et préfixes non concordants restent à traiter. Le même morceau peut compter plusieurs références.

| Politique | Étendues internes concordantes | Étendues et labels concordants | Label de tête globale |
|---|---:|---:|---:|
| Hiérarchie libre | 1 259 / 3 022 | 1 193 / 3 022 | 77 / 118 |
| Tête terminale imposée | 1 229 / 3 022 | 1 201 / 3 022 | 114 / 118 |
| Arbre naïf ramifié à droite | 390 / 3 022 | 384 / 3 022 | 114 / 118 |
| Arbre naïf ramifié à gauche | 332 / 3 022 | 311 / 3 022 | 114 / 118 |

Les dénominateurs des étendues excluent les feuilles et le nœud global ; le label de tête est comparé littéralement, pas l'identité exacte de l'accord parmi des répétitions. Les deux politiques naïves utilisent une tête droite par regroupement. Aucun arbre complet exactement retrouvé n'a été enregistré. Les 198 jonctions non résolues sur 3 140 ne sont pas des erreurs annotées, mais des abstentions relationnelles dans les arbres construits. 900 dépendances non adjacentes étayées par les règles, dont 205 partagent une étendue et un label avec la référence (pas nécessairement les mêmes arcs de dépendance).

Témoins positifs, indices de symboles à partir de zéro, fin exclue :
- Birk's Works : prolongation, étendue [0,16], tête 0 (fa), dépendant 3 ; substitution, étendue [10,14], tête 13 (do), dépendant 11.
- Wayne's Thang : dominante ordinaire, étendue [10,16], tête 14 (mi), dépendant 12.
- Mack the Knife (titre JHT Mac The Knife) : préparation associée, étendue [8,15], tête 14 (fa), dépendant 12.
- Blue Lou : changement de qualité à racine identique, étendue [17,26], tête 25 (fa), dépendant 21.

Contre-exemples : Equinox, prolongation [3,12], tête 3, dépendant 6 ; Blues For Wood, substitution [4,12], tête 11, dépendant 4 ; ces deux étendues ne figurent pas dans l'arbre de référence. L'augmentation des accords locaux plausibles ne suffit donc pas à garantir la bonne structure. La tête terminale améliore le label global et légèrement le nombre de groupes étiquetés, mais perd des concordances d'étendue.

## Limites et prochaine étape

H26 reste clos à 100 % dans les neuf périmètres antérieurs, sans prétendre couvrir ce nouveau chantier universel. H39 reste à 80 %, H29 à 60 % : la structure interne est partiellement comparée aux annotations, mais la convergence avec le sonore demeure sans témoin positif. H25 reste à 80 %. Prochaines priorités : arbres ouverts et alignement de répétitions, formes/temps métriques, dépendances à longue distance avec preuve de préparation/destination plus forte, et partitions avec accompagnement réel. La politique terminale est un modèle concurrent, pas une garantie de tonique. Aucune modification de CI, aucune nouvelle musique ni suite de tests. Les modifications concurrentes du rythme R12 sont conservées.
