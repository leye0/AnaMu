# M07–M09 — Réécritures natives et confrontation aux charpentes motiviques

## Contrat et sources

Suite de [réécritures combinées](combined-rewrites-execution.md), [réécritures segmentées](segmented-rewrites-execution.md) et [réductions locales](motif-reduction-execution.md). MUTH-304 (variantes de sujet et ornements de BWV 848/851), MUCO-242 (densification), CM-221 (variation), MUTH-528 (surface/structure), MUTH-150 et MUTH-251 (embellissement). Les relations sont réutilisables pour examiner des réalisations proposées, sans moteur de composition.

Le scanner segmenté indexe les blocs par leurs premiers offsets de référence et de réponse. Un successeur doit être strictement ultérieur sur les deux axes, ou partager exactement l'appui terminal. L'ordre des blocs compatibles ne change pas. Pour une chaîne partielle finissant à l'offset i de la référence de longueur N, avec A appuis, au plus A+N-i-1 appuis finaux sont possibles. Pour une couverture c=p/q, le dernier offset de réponse ne peut dépasser le premier offset + floor((A+N-i-1)q/p)-1. La limite borne les successeurs sans exclure aucune chaîne admissible. Les budgets de preuve et de relations restent inchangés ; le blocage ne prétend pas représenter une recherche exhaustive.

Le module motif_reduction_alignment raccorde les deux scanners de réécriture aux graphes de réduction sur le même axe. Deux appuis consécutifs conservent soit des attaques adjacentes, soit un saut exactement étayé par une arête de réduction dont les IDs des deux extrémités et de toutes les attaques intérieures concordent. On distingue soutien complet, partiel et absent pour chaque lacune ; aucun coût d'édition ou verdict de fonction ne remplace cette distinction. Un appui extérieur unique permet également de relever une réduction locale de frontière, mais ne résout pas la correspondance de l'autre extrémité. Les IDs et indices des arêtes relient métrique, contexte vertical et épisodes D02. Les observations initiales ne sont pas filtrées selon ces résultats.

Raccord aux parcours natifs de partition à sujet explicite, familles autonomes, et motifs MIDI. La démonstration ci-dessous concerne les deux parcours de partition ; les exécutions MIDI antérieures ont validé les noyaux, pas encore cette nouvelle jonction native MIDI.

## Exécution musicale native

[Run 48077202630](https://github.com/leye0/AnaMu/actions/runs/48077202630), job 147515229298, succès, checkout 6f12b8ac6382fb6d253025ed2d4a3379b200f070. Installation du vrai paquet, puis `python analysis/validation/m07_m09_native.py`. Deux partitions Humdrum intégrales à la révision 5095752e0503c63663f28f4b8d21a5b6ea081a08, blobs Git recalculés : BWV 851 573e2113a30397d17acc760ec4b8b8ed22705d6e, BWV 848 fc22a8a33080e381d1630f48778b61f9ce60df28. 694 et 1410 attaques monophoniques, 9 et 12 entrées intégrales de la route stricte. Références fournies : BWV 851 spine:3, 12 attaques ; BWV 848 spine:3 et spine:2, 17 attaques chacune. Aucun départ annoté fourni aux scanners ; annotations consultées après recherche.

| Œuvre | Axe | Réécritures combinées | Chaînes segmentées | Unités de travail segmenté |
|---|---|---:|---:|---:|
| BWV 851 | Chromatique | 25 | 311 | 83 566 |
| BWV 851 | Écrit | 85 | 2 339 | 186 860 |
| BWV 848 | Chromatique | 23 | 387 | 543 432 |
| BWV 848 | Écrit | 34 | 2 673 | 1 138 282 |
| Total | | 167 | 5 710 | |

Les 13 départs annotés sont présents dans le résultat combiné (8 BWV 851 et 5 BWV 848), sur chacun des axes, sans prétendre que toutes les hypothèses sont des sujets. Les limites restent des candidats, non une segmentation perceptive certifiée.

- BWV 851 tick 10320 : douze appuis écrits, offsets +1 puis +3, 5+7 attaques ; jointure attestée. Tick 30480 : 11/12 appuis, dernière date omise sur la grille, pas d'effacement certain du son. Tick 47760 : les douze appuis et deux ajouts (offsets réponse 10 et 12). Les deux lacunes ne reçoivent pas toutes le même soutien de réduction.
- BWV 848 ticks 45840 et 83280 : 17/17 appuis et une note de passage insérée ; toutes les lacunes internes étayées, avec absence d'épisode dissonant D02 au premier endroit et un épisode au second. Les rangs métriques 0,0,2 et 0,0,1 ne fondent pas un filtre obligatoire de faiblesse métrique.
- BWV 848 ticks 18000 et 97680 : 16/17 appuis, substitution initiale et insertion ; la broderie de frontière est reliée au premier appui, avec les épisodes D02 [49,50] et [336,337] sur l'axe écrit. On ne transforme pas cette observation en correspondance intégrale de la tête.
- Contre-cas BWV 848 tick 49680 : 16/17 appuis, dernière hauteur déplacée d'une octave ; aucune réduction locale de frontière dans le meilleur témoin, conformément à la distinction entre substitution et ornement.
- Les relations segmentées comprennent aussi des rapprochements sans réduction étayée : BWV 851 écrit, 1 118/2 339 ; BWV 848 écrit, 1 535/2 673. Ce ne sont ni des échecs du détecteur ni des identités thématiques certifiées.

## Recherche autonome et effet de l'indexation

Même run : route complète score_motif_context sur BWV 851 intégrale, fenêtres 4–16 attaques et plage de références familiales [0,1) par axe (203 références éligibles chromatiques, 350 écrites). 15/25 réécritures combinées et 286/4 949 chaînes segmentées, respectivement ; unités de travail 137 568 et 524 441. Les deux rapports déclarent explicitement la portée partielle de leur liste de références. Pas de prétention à l'exhaustivité sur toute la liste.

Comparaison aux [runs 48076449238](https://github.com/leye0/AnaMu/actions/runs/48076449238) et [48076740852](https://github.com/leye0/AnaMu/actions/runs/48076740852) : avant indexation, BWV 851 chromatique donnait 311 chaînes à 2 120 415 unités de travail ; après indexation et borne 83 566 (environ -96,1 %). Les 311 relations, 2 774 blocs et les comptes de soutien interne concordent. BWV 851 écrit après indexation seule : 2 339 relations à 3 341 101 unités, puis 186 860 avec mêmes comptes de blocs et de soutien interne. Les autres parcours auparavant bloqués terminent aux budgets ordinaires. Les unités sont des compteurs abstraits, pas une mesure de temps CPU. La vérification indépendante exhaustive sur les entrées antérieures reste dans les rapports M07/M08 ; ici la confrontation porte sur les sorties natives et les annotations existantes, pas une nouvelle énumération indépendante de toutes les chaînes.

## Décision de clôture

M07 et M08 sont terminés au sens de DEFINITION_OF_DONE dans leurs contrats documentés : références explicites et familiales, appuis internes et frontières concurrentes, grilles locales, insertions, omissions, substitutions et plusieurs jointures, rapports de temps non uniformes, alternatives et preuves réutilisables. Les annotations, contre-cas et résultats natifs établissent les distinctions essentielles. Optimisation sur des plages plus larges, attribution de fonction thématique et segmentation perceptive autonome ne sont pas des conditions nouvelles de clôture ; elles restent suivies dans les sujets correspondants. Les bornes de recherche et jointures non inférées demeurent explicites.

M09 : la comparaison des charpentes entre occurrences et les ornements de frontière sont maintenant opérationnels et démontrés sur partition native. Restent la réduction d'ornements non stepwise avec contexte fonctionnel, notamment l'appoggiature, et une preuve de la nouvelle jonction sur MIDI natif. Ne pas confondre le soutien local d'un passage ou d'une broderie avec la démonstration d'une fonction harmonique ni imposer une hiérarchie globale unique.
