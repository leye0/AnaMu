# R21 — Espacement, articulation et contexte agogique : clôture

Sources : [COND-217](../../docs/courses/berklee/COND-217.md), « Avant ou après la même attaque », Dodson et Sloboda ; [CM-320](../../docs/courses/berklee/CM-320.md), conservation de battue ou de mesure ; [MUSP-240](../../docs/courses/mcgill/MUSP-240.md), débit et horloge ; [R05.e](r05e-ornament-accent-native.md), appui, dissonance et résolution. Les comparateurs AnaMu ne sont pas des performances humaines ni des devoirs universitaires authentifiés.

Exécutions natives [première](https://github.com/leye0/AnaMu/actions/runs/48226151889) et [finale](https://github.com/leye0/AnaMu/actions/runs/48226285439), réussies. Checkout final `5c579bf909406b21bb06817bc3f5f802e99368a1`, fusion `e9bdc282dd6b9c9722efe481cd88d6108babb0dd`. Commandes : `python analysis/validation/r21_native.py`, puis deux CLI intégrales `python -m anamu_analysis analyse` sur COND-217/avant-apres-la-meme-attaque.mid et rubato-tempo-voix.mid, profil GM1. Sorties natives examinées, rendu Markdown du premier parcours examiné. Le second parcours sélectionne CM-441 après 34 entrées admissibles examinées pour une preuve de tenue concurrente.

| Entrée | Attaques | Groupes de contraste d'espacement simple | Groupes de contraste agogique contextualisé |
|---|---:|---:|---:|
| COND-217/avant-apres-la-meme-attaque.mid | 295 | 3 | 0 |
| COND-217/rubato-tempo-voix.mid | 54 | 2 | 8 |
| CM-320/quatre-temps-deux-horloges.mid | 234 | 2 | 15 |
| MUSP-240/accelerer-quoi.mid | 348 | 28 | 107 |
| OCOMP-250/retard-appoggiature.mid | 15 | 0 | 0 |
| CM-221/exemple.mid | 14 | 1 | 1 |
| mutopia-2227-main/score.mid | 1896 | 6 | 86 |
| mutopia-1651-DavidEtJonathas-3/score.mid | 2350 | 57 | 133 |
| CM-441/exemple.mid | 82 | 0 | 7 |
| Total | 5288 | 99 | 357 |

Les catégories de contrastes se recoupent : 141 comparaisons avec groupes d'attaques polyphoniques, 51 avec frontière d'horloge interne, 197 avec espacement nominal identique et espacement physique différent, 391 avec classes actives différentes. Ces comparaisons ne constituent pas autant de phénomènes perceptifs indépendants.

## Interprétations démontrées

- COND-217, cible ré (74), phase 0, triplet [72,74,72] : les quatre variantes indépendantes sont retrouvées par rapport au tick 3840. Intervalle avant 240→360 ticks, intervalle après 480→600, gate 326→451, vélocité 68→95. La troisième modification réduit l'écart de relâchement avant prochaine attaque de 154 à 29 ticks, tandis que la deuxième l'accroît à 274. Le gate de référence vaut exactement 1018750/3 µs.
- COND-217 rubato, cible 10080 : intervalles avant/après de 480 ticks inchangés, mais durées physiques 833333 et 1071429 µs ; la tenue nominale de 390 ticks change également de durée physique. Une autre occurrence avec le même espacement montre des classes actives [5,9] puis [5] du fait du déplacement de l'autre couche.
- CM-320, triplet d'accords [[54,57,62],[55,59,62],[55,59,62]], ticks cibles 8640 et 41280 : intervalle après 15360→11520 ticks mais 6 secondes dans les deux cas ; les gates de l'accord cible passent de 15040 à 11280 ticks, chacun de 5,875 s, et l'inactivité avant l'attaque suivante reste 125 ms. Les variations nominales ne sont donc pas nécessairement agogiques en temps physique.
- MUSP-240 : des groupes de hauteurs et dates nominales identiques ont un espacement physique divisé par deux ; distinguer ces contrastes des modifications de débit et de contexte vertical.
- Corpus mutopia-2227 : aux ticks 4128 et 7968, même triplet d'octaves et mêmes intervalles, gates et vélocités ; classes actives [0,7,10] puis [4,7,10]. Le contexte change sans modifier l'articulation locale. Aux ticks 10368 et 46080, une autre comparaison d'octaves combine différence de durée physique, frontière d'horloge et contexte.
- CM-441, couche [0,0], triplet [74,76,79], cibles 960 et 4800 : gate de 408 ticks (425 ms), intervalle de 480 ticks (500 ms) ; le relâchement du mi précède la prochaine attaque de 75 ms, mais trois puis quatre notes déjà tenues dans la couche maintiennent une activité de touche jusqu'à l'attaque suivante. Les classes actives passent de [0,4,7] à [2,4,5,7,11]. Un intervalle individuel sans touche ne prouve donc ni silence de la couche ni silence acoustique. Aucun gate individuel à écart signé négatif n'a été retrouvé dans les contrastes sélectionnés ; la tenue concurrente est le cas positif observé.
- Le témoin retard/appoggiature ne présente pas de triplet répété admissible pour cet opérateur ; les observations harmoniques et d'appui R05.e restent pertinentes, sans imposer une correspondance artificielle.

## Clôture proportionnée

Le noyau réutilisable `agogic_relations.py` sépare intervalles avant/après, durée de touche, écart signé de relâchement, inactivité de la couche, vélocité, classes actives et horloge intégrée. Il conserve les identifiants, accepte les groupes polyphoniques sans supposer de voix, compare les mêmes groupes ordonnés à une phase métrique déclarée et s'abstient si les relâchements sont ambigus. Ces opérations évaluent aussi une réalisation future selon des contraintes de placement et de tenue, sans générateur distinct. R21 est clos dans le périmètre symbolique démontré selon la Definition of Done. Les accents réellement perçus, l'enveloppe sonore, l'articulation acoustique et les fonctions harmoniques inférées relèvent des entrées et opérateurs appropriés (R27/R28 et domaines voisins) ; aucune nouvelle preuve d'écoute ni validation positive de chevauchement individuel n'est revendiquée. Aucun corpus ni CI existante modifié.