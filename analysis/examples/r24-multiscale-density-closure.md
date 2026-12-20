# R24 — Densité temporelle, débit et distribution des sources : clôture symbolique

Sources : [MUSP-240](../../docs/courses/mcgill/MUSP-240.md), « Accélérer quoi ? » ; [OMPRD-386](../../docs/courses/berklee-online/OMPRD-386.md), PR-2 et PR-3 ; [débit](temporal-expression-execution.md), [redistributions](r14-r15-distribution-cycles-native.md), [préparations](r23-arrival-preparation-closure.md). Les comparateurs MIDI originaux ne sont pas des mesures de perception humaine.

Exécutions [initiale](https://github.com/leye0/AnaMu/actions/runs/49054083029) et [finale](https://github.com/leye0/AnaMu/actions/runs/49054177042) réussies. Checkout final `cded960e90838d277512ef0f2e59ed49c60be550`, fusion `ad0d717549c346c3fff7f9118603750cb904a632`. Commandes : `python analysis/validation/r24_native.py` et `python -m anamu_analysis analyse docs/courses/berklee-online/OMPRD-386/lineaire-versus-superpose.mid --midi-profile gm1 --out /tmp/r24`. Sorties natives et extraits Markdown examinés. Aucun nouveau morceau.

| Entrée | Attaques | Régions | Fenêtres de noire | Mesures | Blocs complets de quatre mesures |
|---|---:|---:|---:|---:|---:|
| MUSP-240/accelerer-quoi.mid | 348 | 1 | 84 | 28 | 7 |
| OMPRD-386/lineaire-versus-superpose.mid | 80 | 1 | 32 | 8 | 2 |
| CM-343/deux-percussionnistes-hocket-vers-simultaneite.mid | 64 | 1 | 32 | 8 | 2 |
| CM-343/deux-interpretes-ou-un-meme-motif.mid | 64 | 1 | 32 | 8 | 2 |
| OMPRD-386/fills-meme-arrivee-trois-versions.mid | 294 | 1 | 96 | 24 | 6 |
| OCMUS-105/meme-groove-tempo-variable.mid | 320 | 1 | 64 | 16 | 4 |
| CM-441/exemple.mid | 82 | 1 | 32 | 8 | 1 |
| mutopia-2227-main/score.mid | 1896 | 5 | 208 | 90 | 18 |
| Total | 3148 | 12 | 580 | 190 | 42 |

Les 812 fenêtres se recouvrent entre échelles, et ne sont pas autant d'observations indépendantes. Les fenêtres de noire en fin de mesure et les mesures finales peuvent être partielles ; les taux utilisent leur longueur effective.

## Interprétations démontrées

- OMPRD-386, linéaire/superposé : au tick 7680, 12→8 attaques, toujours huit dates, quatre→zéro dates simultanées ; six→quatre attaques par seconde, toujours quatre dates par seconde. La grille compatible reste 240 ticks. Au niveau de quatre mesures : 48→32 attaques, 32 dates conservées. Aucun changement de vitesse globale n'est nécessaire pour cette différence de multiplicité.
- CM-343, hocket : huit attaques restent huit, mais huit dates deviennent quatre ; quatre dates de simultanéité apparaissent. La moyenne nominale des touches actives reste 5/24, le maximum passe de un à deux. Les instants sans touche active augmentent de 1520 à 1720 ticks par mesure. La densité d'événements, la concentration temporelle et l'occupation verticale ne sont donc pas interchangeables.
- CM-343, deux interprètes : même union, mêmes huit attaques et mêmes durées globales, mais quatre attaques migrent de la source [2,9,76] vers [1,9,76] au tick 7680. La relation ne prouve ni l'identité des instrumentistes ni un changement de timbre entendu.
- OMPRD-386, fill C : au tick 36480, douze attaques restent douze mais huit dates deviennent douze ; la grille compatible passe de 240 à 120 ticks. Le cas B (tick 21120) passe de 12 à 15 attaques et de huit à douze dates. R23 conserve le contexte d'arrivée et les inactivités terminales distinctes de l'inactivité totale dans une fenêtre.
- MUSP-240 : les 28 mesures, y compris les quatre respirations sans attaque, restent dans la courbe ; A et C ont les mêmes comptes mesure par mesure, mais les débits physiques de C doublent (par exemple 7 dates en trois noires, de 100000/38961 à 200000/38961 dates/seconde). A/B modifient la figuration de harpe sans changer la durée de la fenêtre active, comme l'établit aussi l'opérateur de débit antérieur. Dans B, deux mesures successives gardent 17 attaques mais passent de 12 à 10 dates et redistribuent une attaque entre sources.
- OCMUS-105 : quatre changements adjacents de débit physique à densité nominale conservée sont retrouvés sur la courbe de mesures. Au tick 23040, les 20 attaques, huit dates et leurs positions relatives restent identiques ; les dates/seconde passent de 2000000/576923 à 500000/138889. Le bloc de quatre mesures final contient aussi un contraste de débit à densité nominale conservée.
- CM-441 : la transition de sept à huit attaques avec quatre dates inchangées peut augmenter le maximum de touches actives de quatre à cinq. La dernière mesure partielle n'est pas assimilée à une mesure pleine.
- mutopia-2227 : cinq régions, 90 fenêtres de mesure. Au tick 2304, 21 attaques restent 21, huit dates deviennent six, avec une attaque transférée entre deux sources. Au tick 24768, seize attaques et cinq dates restent identiques avec redistribution de deux attaques. Quinze contrastes de multiplicité à dates inchangées, dont trois supplémentaires après conservation des multiplicités à chaque date, sont retrouvés. Ces phénomènes se manifestent dans un passage continu, non seulement dans les comparateurs isolés.

## Réemploi et limites

Le noyau `density_relations.py` fournit des profils sur des fenêtres explicites : comptes, multiplicités par date, géométrie relative, dates/attaques par noire et par seconde (horloge exacte), répartition par source, occupation de touches fiable et grille arithmétique compatible. Les mêmes relations peuvent évaluer une réalisation future sous des contraintes de débit, d'effectif ou d'occupation. Les courbes adjacentes se conservent avec les identifiants des attaques ; les fenêtres vides et les tenues qui traversent leur frontière sont prises en compte. Les sources sont distinguées par piste et canal, et par touche brute sur le canal 9 ; une touche brute n'est pas une identification acoustique. La moyenne d'occupation est pondérée par les ticks nominaux, pas par l'énergie sonore ni le temps physique. L'absence de carte de tempo cohérente interdit le taux en secondes, sans empêcher les comptes nominaux. La grille arithmétique ne prouve ni la subdivision notée ni la battue perçue.

Les mécanismes symboliques R24.a–d et la redistribution de R24.e sont démontrés. La densité effectivement entendue n'est pas évaluée ici : aucun test perceptif, aucune comparaison audio de densité et aucune mesure de masquage spectral ne sont revendiqués. Les indices de densité symbolique restent disponibles pour les travaux d'acoustique R27 et les domaines D05/D06/D07. Clôture du périmètre symbolique ; limite perceptive conservée explicitement. Aucune CI existante ni corpus modifié.
