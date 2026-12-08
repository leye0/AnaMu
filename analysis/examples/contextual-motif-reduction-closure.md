# M09 — clôture des charpentes motiviques contextualisées

Exécution réelle sur les routes natives, [Actions 48078416989](https://github.com/leye0/AnaMu/actions/runs/48078416989), commit fca974e26c421063bb10ee926a562df0d49cc784, commande `python analysis/validation/m09_contextual_ornaments.py`.

La réduction conserve les attaques et propose des arêtes de saut, non une suppression irréversible. Les appoggiatures, échappées et anticipations ou préparations réattaquées sont proposées uniquement lorsque les trois identifiants (préparation, patient, résolution) concordent avec un épisode D02, que le patient est attaqué et ne se prolonge pas dans la résolution. Les intervalles, partenaires, métrique et épisodes restent disponibles. Un accord avec D02 n'est pas une preuve indépendante de fonction harmonique.

| Entrée | Route | Arêtes | Apport contextuel |
|---|---|---:|---|
| OCOMP-250, retard-appoggiature.mid (15 attaques) | MIDI native | 3 | 1 appoggiature |
| MUCO-242, exemple.mid (46 attaques) | MIDI native | 3 | 3 passages géométriques |
| BWV 848 (1 410 attaques) | Entrées, axe écrit | 761 | 28 appoggiatures, 6 échappées, 1 anticipation réattaquée |
| BWV 851 (694 attaques) | Motifs autonomes, axe écrit | 396 | 16 appoggiatures, 16 anticipations réattaquées, 8 échappées, 4 préparations réattaquées |

Les axes chromatiques des partitions, sans contexte écrit fourni, donnent respectivement 726 et 353 arêtes. Les différences ne sont pas toutes additives : une arête géométrique de BWV 851 est requalifiée par son épisode contextuel. Dans OCOMP-250, do-fa-mi (60,65,64), ticks 4320/5760/6240, reçoit une appoggiature avec deux partenaires et rangs métriques 1/2/1 ; le fa tenu depuis 480 et dissonant à 1920 n'est pas traité de cette façon. Les trois patients associés à des rôles tenus sont conservés dans les témoins. Dans BWV 851, les témoins écrits comprennent 52/55/53 (ticks 10920/11040/11160) et 55/57/57 (12240/12360/12480), ce dernier une anticipation réattaquée.

La jonction MIDI native MUCO-242 produit deux relations combinées et 79 chaînes segmentées ; 63 chaînes ont au moins un intervalle interne soutenu, et six ont un indice de frontière. Les deux relations combinées n'ont pas de saut étayé : ce résultat négatif est conservé. Dans BWV 848 les 2 673 chaînes segmentées écrites ont 1 378 relations partiellement ou entièrement soutenues par un saut interne, dont des appuis d'appoggiature et d'échappée. Dans BWV 851, le lot autonome [0,1) sur chaque axe donne 15/25 relations combinées et 286/4 949 chaînes segmentées ; les appuis contextuels se propagent à ces rapports, notamment 487 occurrences d'arêtes d'anticipation réattaquée et 90 de préparation réattaquée sur les chaînes écrites. Ces nombres comptent des usages d'arêtes, pas autant d'ornements distincts.

## Décision

M09.a–d sont clos dans le contrat local exact et conditionnel documenté : plusieurs charpentes, géométrie, métrique, notes verticales, passages et broderies annotés, raccord D02, appoggiatures et autres rôles attestés, et jonction native aux réécritures. La fonction harmonique globale, les ornements non attestés, l'interprétation perceptive et une unique segmentation structurelle ne sont pas déduits. Ils relèvent de la maintenance et des sujets transversaux, non d'une promesse de réduction universelle. Les limites et les budgets de la preuve précédente restent applicables ; les lots autonomes cités ne couvrent pas toutes les références.
