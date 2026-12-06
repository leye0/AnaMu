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


## Extension H29 — Métrique et mouvements de notes effectivement écrits

Sources de savoir réutilisées : MUTH-528 Q2 et MUTH-151 Q1 (hiérarchie, appuis et forme), HR-112/HR-211 (guides, dominantes et substitutions), H26 (réductions et partitions concurrentes) et H27 (degrés réellement notés). La pondération métrique est une hypothèse AnaMu, non une règle attestée par ces cours.

Le noyau conserve la politique harmonique seule et calcule une alternative métrique à partir des mesures déclarées : premier temps, milieu en 4/4, autres positions, ou métrique indisponible. Les têtes situées sur une position plus forte et les scissions en début de mesure reçoivent un bonus faible, pondéré par l'étendue ; les jonctions non résolues ne sont pas promues. Le classement expérimental n'est pas un verdict perceptif. Les coupes de phrase H26 sont comparées à leur profondeur dans l'arbre, et non simplement à leur présence parmi les scissions (toute frontière de symbole apparaît dans un arbre binaire complet). Les limites des unités de rôle formel sont également localisées si un rôle existe. Aucun rôle formel positif dans les lead sheets examinées.

[Run 47701297580](https://github.com/leye0/AnaMu/actions/runs/47701297580), commit `7a55466386b9e6415b96f4e7e98cdb8e57cc5597`, et [run 47701497951](https://github.com/leye0/AnaMu/actions/runs/47701497951), commit `a0ac4e4f551e1ff16401b27c72b6a9ac5a00be96`, réussis ; résultats examinés dans les journaux. Même ensemble d'évaluation JHT de 118 arbres et 3 022 étendues internes, pas d'apprentissage sur les annotations. Les résultats de l'harmonie seule restent inchangés.

| Politique | Étendues concordantes | Étendues et labels concordants | Tête globale concordante |
|---|---:|---:|---:|
| Harmonie seule | 1 259 | 1 193 | 77 |
| Harmonie + tête terminale | 1 229 | 1 201 | 114 |
| Harmonie + métrique | 1 060 | 1 015 | 89 |
| Harmonie + métrique + tête terminale | 993 | 968 | 114 |

La métrique change les groupes/labels prédits dans 94 références sur 118, améliore leur nombre de concordances dans 15 et le réduit dans 66 ; 37 égalités de nombre. Le modèle métrique libre retrouve 12 têtes globales de plus, mais perd 178 concordances étiquetées internes. La métrique est donc conservée comme alternative expérimentale, jamais promue comme modèle par défaut. Sur les 24 domaines hiérarchiques des partitions écrites, 16 arbres changent (comparaison de structure et têtes). La baisse sur le corpus de référence interdit de présenter cette heuristique comme une amélioration générale.

### Confrontation des guides écrits et des dépendances

Le module `declared_resolution.py` recherche uniquement une dominante déclarée immédiatement suivie d'une destination majeure ou mineure compatible (quarte ascendante ou demi-ton descendant). Il exige deux tranches contiguës au changement réel de symbole, dans la même portée de déclaration, puis une seule note sur la même ligne écrite dans chacune. Les classes des guides sont relatives à la destination, avec mouvement signé et appartenance écrite aux deux symboles ; les intervalles concert et écrits sont vérifiés. Les notes absentes, lignes ambiguës, graphies/autres mouvements restent distingués. Les arcs structurels adjacents reçoivent les liens vers les identifiants d'observation et de notes, sans assimiler une dépendance à longue distance à un mouvement de voix. Le résultat est intégré sous `declared_resolution_evidence` dans `score_notation_context`. Les notes de mélodie ne deviennent pas un accompagnement.

Deuxième run : 14 sources exécutées, 12 abstentions préexistantes. 61 frontières éligibles, toutes reliées aux arcs adjacents de la meilleure lecture harmonique sur ce corpus :

| Statut | Frontières |
|---|---:|
| Une tendance écrite compatible | 11 |
| Deux tendances écrites compatibles | 0 |
| Autre mouvement de guide | 4 |
| Aucun guide dans la tranche source | 37 |
| Tranches de frontière indisponibles | 9 |

Exemples vérifiés (clés MIDI pour les hauteurs écrites, pas performance MIDI) :
- Alexander's Ragtime Band : si4–do5 (71–72), tick 120, mesure native 15 note 4 vers 16 note 1 ; sensible de do.
- Jeanie with the Light Brown Hair : si4–do5, tick 128, mesure native 16 note 3 vers 17 note 1.
- Limehouse Blues : si bémol4–la bémol4 (70–68), tick 433440, mesure native 11 notes 3–4 ; septième vers tierce mineure de fa.
- Tin Roof Blues : ré bémol5–do5 (73–72), tick 201600, mesure native 5 note 1 vers 6 note 1 ; septième vers tierce de la bémol.
- Oh, Lady Be Good! : do5–si4 (72–71), ticks 30240 et 352800, septième vers tierce de sol.
- Squeeze Me : sol4–fa4 (67–65), tick 241920, septième vers tierce mineure de ré ; mi4–fa4 (64–65), tick 564480, sensible de fa.

Les onze témoins positifs concernent une seule tendance à la fois ; les 4 autres mouvements ne sont pas nécessairement des erreurs musicales. Aucun témoin simultané de deux guides, aucune résolution substituée positive dans les exemples remontés, aucune concordance positive avec les arrivées H26 et aucun rôle formel positif dans ces lead sheets. La convergence des déclarations avec les notes écrites est désormais attestée localement, non une validation de la polyphonie ni une amélioration de l'arbre entier. Les trois partitions pédagogiques HR-211, HR-212 et MUTH-251 examinées ne contiennent pas de balises de symbole : elles ne sont pas utilisées comme faux témoins de ce parcours. Prochaine étape : partitions accompagnées ou rapprochement des trajectoires de sonorités observées, des motifs et des rôles formels, sans fabriquer de déclarations.

H29 reste à 60 %, H25/H39 à 80 %, H26 à 100 % dans son périmètre antérieur. Aucune modification de CI, aucune composition ni suite de tests, aucun corpus ajouté.
