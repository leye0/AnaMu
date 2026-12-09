# R23 — Préparations, levées et arrivées : clôture

Sources : [OMPRD-386](../../docs/courses/berklee-online/OMPRD-386.md), apprentissage C et PR-2 (position et destination du fill) ; [COND-217](../../docs/courses/berklee/COND-217.md), appui et levées indépendantes ; [OCOMP-485](../../docs/courses/berklee-online/OCOMP-485.md), repères d'arrivée préservés ; [préparations contrastées](structural-rhythm-execution.md). Les comparateurs pédagogiques d'AnaMu ne sont pas des performances humaines.

Exécutions [initiale](https://github.com/leye0/AnaMu/actions/runs/48230704241) et [finale](https://github.com/leye0/AnaMu/actions/runs/48230811783) réussies. Checkout final `d3ce86f8f2d1c33a4138915e76493cfafe1c08fa`, fusion `e868423fa1066310f3bd6493a52e0485cecb9c76`. Commandes : `python analysis/validation/r23_native.py` puis `python -m anamu_analysis analyse docs/courses/berklee-online/OMPRD-386/fills-meme-arrivee-trois-versions.mid --midi-profile gm1 --out /tmp/r23`. Sorties natives et extraits Markdown examinés. Huit MIDI préexistants, 5247 attaques, aucune modification des entrées.

| Entrée | Attaques | Contextes d'arrivée | Groupes de continuation exacte | Comparaisons transformées |
|---|---:|---:|---:|---:|
| OMPRD-386/fills-meme-arrivee-trois-versions.mid | 294 | 1 | 1 | 0 |
| OCOMP-485/trois-mesures-ou-quatre.mid | 423 | 28 | 4 | 28 |
| COND-217/rubato-tempo-voix.mid | 54 | 1 | 1 | 0 |
| OCMUS-105/quatre-quarts-contre-cycle-trois-temps.mid | 68 | 1 | 1 | 0 |
| OMPRD-386/lineaire-versus-superpose.mid | 80 | 0 | 0 | 0 |
| CM-441/exemple.mid | 82 | 2 | 0 | 0 |
| mutopia-1651-DavidEtJonathas-3/score.mid | 2350 | 40 | 0 | 7 |
| mutopia-2227-main/score.mid | 1896 | 10 | 0 | 4 |
| Total | 5247 | 83 | 7 | 39 |

Les candidats se recoupent et ne sont pas des annotations indépendantes de fonctions formelles. Treize contextes comportent des entrées tardives de source poursuivies à la barre (11 et 2 dans les deux projections d'opéra).

## Résultats musicaux

- OMPRD-386 : les arrivées aux ticks 7680, 23040, 38400 ont chacune une continuation commune de quatre mesures et 49 attaques, égalité des dates, sources, hauteurs et vélocités. L'opérateur précédent n'en vérifiait que deux. Les préparations ont respectivement 6/6, 6/9 et 8/4 attaques par demi-mesure ; leur dernière attaque précède l'arrivée de 240, 120 et 600 ticks ; inactivité de touche de 188, 73 et 556 ticks. Le dernier cas conserve le nombre total d'attaques du premier, mais modifie leur répartition et ménage un espace d'environ 668 ms. La continuité d'un sample ou de la réverbération n'est pas mesurée.
- OCOMP-485 : trois reprises après fenêtres d'ensemble sans attaque, ainsi que des entrées de couches aux barres. Exemple tick 30240 : mesure précédente sans attaque avec 1440 ticks d'inactivité de touche ; le contexte sur deux mesures contient quatre attaques. Les continuations transformées ne présupposent pas une nouvelle fonction de phrase ; une variation de hauteur seule dans la préparation n'est plus suffisante pour les produire.
- CM-441 : arrivée unique au tick 7680, cinq sources nouvelles par rapport à la mesure précédente ; fenêtres de deux mesures, une mesure et une demi-mesure, respectivement 15, 7 et 2 attaques, 72 ticks d'inactivité terminale. OCMUS-105 : entrée de la couche de cycle au tick 11520, cadre rythmique conservé. Ces candidats ne sont pas nécessairement des fills.
- David et Jonathas, tick 18432 : la source [2,2] attaque à 18048, 384 ticks (750 ms) avant la barre, puis à la barre ; les autres sources sont déjà actives. La levée de source est distincte d'un silence global. Au tick 178944, toute la mesure précédente commence ses attaques dans sa seconde moitié : 15 attaques réparties sur trois dates, sans inactivité terminale. Au couple d'arrivées 102912/107520, 14 attaques de continuation conservent leur géométrie et leurs vélocités mais changent de hauteurs, tandis que les préparations ont 5 et 10 attaques. Une même géométrie rythmique peut donc soutenir deux réalisations harmoniques.
- mutopia-2227 : tick 40320, deux attaques de la source [1,0] à 40128, 192 ticks avant la barre (833333/2 µs), puis deux à la barre ; ce n'est pas une preuve de levée notée. Au tick 10944, fenêtre partielle précédente vide d'attaques mais sans inactivité de touche terminale : des notes restent tenues. Au couple 34176/72768, 58 attaques de continuation gardent dates, sources et hauteurs mais changent de vélocités.
- COND-217 : un retour de géométrie après décalage de voix donne aussi un candidat de préparation ; cela ne transforme pas le rubato en fill. Le témoin linéaire/superposé OMPRD-386 ne fournit aucun candidat suivant ces critères.

## Réemploi et clôture

Les relations communes de `arrival_relations.py` décrivent des fenêtres explicites, densité par segment, intervalles entre dates, dernière attaque, inactivité de touche bornée à la fenêtre, entrées de source, levées candidates et transformation des commandes de continuation. L'horloge est intégrée lorsque sa carte est exploitable ; les relâchements ambigus rendent indisponible l'inactivité de touche. Les préparations transformées sont comparées indépendamment des hauteurs des sources mélodiques, en conservant la distribution rythmique, les vélocités et les touches de percussion. Le mécanisme peut évaluer des préparations proposées pour une arrivée imposée, sans génération de production.

R23 est clos dans son périmètre symbolique selon la Definition of Done. Les arrivées automatiques sont ancrées sur des barres déclarées, avec indices locaux ; une arrivée libre hors barre et l'identification certaine d'une anacrouse notée nécessitent une représentation/segmentation supplémentaire. Un fill désigne ici une interprétation conditionnelle d'une préparation et de sa destination, non une intention prouvée ; les fonctions formelles globales et l'acoustique restent transversales. Les documents distinguent ces limites des relations effectivement exécutées. Aucune suite de tests, CI existante ni corpus modifié.
