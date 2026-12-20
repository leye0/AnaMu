# R17–R19 — Horloges, pivots et rubato : exécution native

Sources : [CM-320](../../docs/courses/berklee/CM-320.md), conservation de la battue ou de la mesure ; [OCOMP-485](../../docs/courses/berklee-online/OCOMP-485.md), leçon 7, pivot métrique et retour de tempo ; [COND-217](../../docs/courses/berklee/COND-217.md), distinction rubato commun/décalage de voix ; [MUSP-240](../../docs/courses/mcgill/MUSP-240.md), quatre versions de la même phrase. Les MIDI pédagogiques préexistants sont des comparateurs AnaMu, non des œuvres attribuées aux cours.

Exécutions GitHub Actions [1](https://github.com/leye0/AnaMu/actions/runs/48076830907) (checkout e0673f270411e7ac61da8c14e710084237908ea8) et [2](https://github.com/leye0/AnaMu/actions/runs/48077072528) (checkout 13cd8554a086a14d4258dd191efed0b40a150616). Étapes natives réussies, journaux des dix entrées examinés ; CLI intégrale réussie sur CM-320 et COND-217 lors du premier run, rapports JSON et Markdown produits également lors du second. Code fusionné : 4c34455ea325ca4a222ecf3e47f73aa0598816cd.

| Entrée | Attaques | Changements d'horloge | Pivots observés des deux côtés | Retours de tempo | Changements intra-mesure |
|---|---:|---:|---:|---:|---:|
| CM-320/quatre-temps-deux-horloges.mid | 234 | 4 | 3 | 1 | 0 |
| COND-217/rubato-tempo-voix.mid | 54 | 2 | 0 | 1 | 0 |
| COND-217/exemple.mid | 30 | 0 | 0 | 0 | 0 |
| MUSP-240/accelerer-quoi.mid | 348 | 1 | 3 | 0 | 0 |
| OCMUS-105/meme-groove-tempo-variable.mid | 320 | 4 | 0 | 0 | 0 |
| OCOMP-485/exemple.mid | 144 | 0 | 0 | 0 | 0 |
| mutopia-1651-DavidEtJonathas-29/score.mid | 1909 | 6 | 1 | 3 | 0 |
| mutopia-1651-DavidEtJonathas-29/vocal.mid | 271 | 6 | 0 | 3 | 0 |
| mutopia-1651-DavidEtJonathas-3/score.mid | 2350 | 15 | 6 | 8 | 0 |
| mutopia-2227-main/score.mid | 1896 | 11 | 0 | 6 | 7 |
| Total | 7556 | 49 | 13 | 22 | 7 |

Les deux projections score/vocal de David et Jonathas 29 ne sont pas deux œuvres indépendantes. Le balayage de sélection a examiné 1314 cartes MIDI d'entrées d'au plus 3000 attaques ; aucun retour compensé exactement à une noire de référence n'a été trouvé dans ce périmètre. Ce balayage n'est pas une analyse musicale intégrale de 1314 morceaux ni une preuve d'absence universelle.

## Interprétations démontrées

- CM-320 : au tick 8640, l'ancienne noire de 500 ms devient 375 ms et la durée de mesure reste 1500 ms ; une couche matérialise la continuité de 1500 ms exactement à la frontière (ancienne blanche pointée = nouvelle ronde). Le retour à 500 ms au tick 24000 multiplie les rapports 4/3 et 3/4 : produit 1, mais écart cumulé -2 s par rapport à l'horloge constante initiale. Les autres équivalences restent candidates, pas des intentions établies.
- COND-217 : entre [1440,2880] et [5760,7200], seul le dessus (piste 2 canal 1) se décale de 58 ticks, horloge et durée inchangées. Entre [1440,2880] et [10080,11520], les deux couches ont leurs dates relatives en ticks inchangées ; les écarts physiques aux trois attaques sont 0, 238096, 476192 µs, et la mesure s'allonge de 714288 µs. Au retour à 72 BPM, cet écart demeure : retour de tempo sans compensation.
- MUSP-240 : six comparaisons de débit, dont les 35 dates initiales de harpe déjà démontrées. Les équivalences locales des intervalles ne démontrent pas une modulation voulue. OCMUS-105 : quatre changements successifs de noire de 576923 vers 500000 µs, écart cumulé -796724 µs à l'horloge initiale sur le passage ; dates nominales et placement préservés sur les comparaisons retenues. OCOMP-485 à tempo fixe constitue un contre-cas : 21 variations de placement sans changement d'horloge.
- David et Jonathas : trajectoires accélérantes et ralentissantes par paliers. Dans la projection score 3, 750000 → 375000 → 250000 µs/noire puis, ailleurs, 250000 → 375000 → 750000. Ce sont des tempi encodés, non une performance humaine continue.
- mutopia-2227-main : sept changements intra-mesure ; [9984,10752] est une mesure complète avec un changement à 10368. Durée effective 833333 + 923076 = 1756409 µs, soit 89743 µs de plus que deux noires initiales. Une mesure nominale n'est donc pas sa durée intégrée lorsque l'horloge change à l'intérieur.

## Réemploi et clôture proportionnée

Les opérateurs de durée exacte, comparaison de figures, décomposition de placement/horloge, trajectoires et départs à une horloge de référence sont des relations réutilisables pour évaluer une réalisation future. La correspondance locale se fonde sur des groupes de hauteurs ordonnés égaux dans les mêmes sources, pas sur une identité de voix inférée ; la référence constante est une hypothèse explicite. Les trajectoires encodées sont des suites de paliers, non des preuves de courbes continues acoustiques.

R17 : clos, horloge exacte, conservation, figures équivalentes, changements intra-mesure et retours démontrés. R18 : reste à établir sur un témoin pertinent une subdivision préparatoire réinterprétée en battue de référence (et non seulement un intervalle commun à deux côtés). La notation explicite et la perception restent dépendantes des entrées appropriées. R19 : clos pour le modèle symbolique demandé, avec débit, accélération/ralentissement encodés, placement local versus ralentissement commun et retour sans compensation démontrés. Le calcul de compensation est conditionnel à une référence ; son cas positif exact n'est pas attesté dans les entrées examinées. Les courbes d'interprétation continue et le rubato perçu nécessitent des preuves de performance/alignement (R27/R31). Ces limites ne sont pas assimilées à une validation positive de compensation.

Aucun nouveau morceau, aucune suite de tests ni modification de CI existante.