# R09 — Dispersion locale, support commun et horloge MIDI

3 décembre 2026. Prolonge [performance-timing-execution.md](performance-timing-execution.md), [trajectoires de phase](r02e-phase-trajectories-execution.md), [R06](r06-rational-subdivision-execution.md) et [R07](r07-swing-backbeat-native.md). Sources : [OPERC-160](../../docs/courses/berklee-online/OPERC-160.md), trois batteurs à 105 BPM et écoute à l'aveugle ; [OMPRD-386](../../docs/courses/berklee-online/OMPRD-386.md), quantification et microtiming ; [MUSP-240](../../docs/courses/mcgill/MUSP-240.md), accélérer quoi ; [COND-217](../../docs/courses/berklee/COND-217.md), rubato tempo/voix. Les prises humaines du Groove MIDI Dataset ne sont pas des copies contrôlées d'une même exécution.

## Mécanismes

Le profil historique conserve les affectations, équidistances, collisions de même touche, statistiques pondérées par attaque et trajectoires. `local_performance.py` ajoute des fenêtres disjointes de quatre mesures nominales /4, rattachées par case de référence ; la dernière fenêtre incomplète est conservée sans comparaison à une fenêtre complète. Les affectations hors région et les cases ambiguës/multiples sont explicitement exclues du support exclusif, sans suppression des attaques originales. Une attaque peut précéder légèrement sa fenêtre nominale ; ce découpage est conditionnel à la grille et n'est pas une segmentation acoustique. Chaque fenêtre conserve les effectifs et statistiques pondérées par attaque, puis exclusives, et les profils de phase exclusifs. Les médianes signées, absolues et MAD sont disponibles en ticks, fractions de noire et microsecondes.

`compare_windows` compare deux fenêtres complètes de même longueur et grille proportionnelle, sur les cases exclusives communes de même position relative et touche brute, avec effectifs de départ, exclusions, identifiants, vélocités, différences de résidus et profils par phase/touche sur support identique. Le choix du même numéro de touche ne démontre pas l'identité d'un timbre acoustique, d'un geste ou d'une intention ; les associations ordinales restent conditionnelles. Les statistiques d'échantillons de taille 1 ne démontrent pas une faible variabilité. Les comparaisons adjacentes intra-prise sont intégrées dans `performance_timing_observations`; l'opérateur inter-prise est réutilisable sur les profils natifs. Pas de score de qualité, d'égalisation artificielle ni de modification d'attaques.

`physical_offset` utilise `TempoClock.between` entre date nominale et date réelle, avec signe et fractions exactes, plutôt qu'une multiplication par un tempo global. Les horloges contradictoires et MIDI type 2 sont exclues. Les conflits ou positions physiques non définies donnent une absence de mesure ; la convention SMF par défaut est distinguée du tempo attesté. Les intervalles traversant un changement de tempo sont signalés. Il s'agit de temps de commande MIDI, non de transitoires audio.

## Exécution native

[Run 47151623234](https://github.com/leye0/AnaMu/actions/runs/47151623234), job 144414339397, commit `175887593378d3af28ed8e64260005c64b39bce5`, succès sur les sept MIDI. [Run 47151862989](https://github.com/leye0/AnaMu/actions/runs/47151862989), job 144415194739, commit `fc82fdb341bb2a0fa3bb553b34cf0d448f3e4629`, succès avec recherche complémentaire sur le corpus. Appels au véritable lecteur MIDI, `performance_timing_observations` et opérateur de comparaison, Python 3.12, installation du paquet natif sur checkout ; journaux JSON récupérés et examinés. Blobs exécutés : local_performance.py `585fb0215a2cb0397ae7344dbbe5f942081fc516`, performance_timing.py `d20dd72f2452c008acde75d6dba9a166d4a20d08`. Pas de tests ou nouveaux morceaux. Le workflow commun [47151617020](https://github.com/leye0/AnaMu/actions/runs/47151617020) échoue encore sur la CLI générale : contrat transversal `voices.written_suspension_units: ['score_counterpoint_context']`. Aucun changement de CI existante ou de ce contrat.

| Entrée | Attaques | Profils agrégés et par touche |
|---|---:|---:|
| GMD drummer1 | 324 | 10 |
| GMD drummer5 | 334 | 9 |
| GMD drummer7 | 254 | 6 |
| OCMUS-105/meme-groove-tempo-variable.mid | 320 | 6 |
| OMPRD-386/microtiming-snare-kick-tous-instruments.mid | 192 | 6 |
| COND-217/rubato-tempo-voix.mid | 54 | 2 |
| MUSP-240/accelerer-quoi.mid | 348 | 3 |
| Total | 1826 | 42 |

Les profils par touche réemploient les mêmes attaques, pas des observations indépendantes. Les 912 attaques humaines donnent 909 affectations uniques et trois équidistances ; les médianes globales signées (-3,+5,-9), absolues (13,13,10) et MAD (13,13,9) en ticks reproduisent les résultats antérieurs. Les 105 BPM encodés correspondent à 571429 µs/noire (PPQ480).

| Prise | M. 1–4 : médiane/MAD/exclusives | M. 5–8 | M. 9–12 | Queue partielle |
|---|---|---|---|---|
| drummer1 | +6 / 14 / 32 | +5 / 10 / 35 | +6 / 7,5 / 32 | -6 / 11 / 34 |
| drummer5 | +26 / 16 / 24 | +15 / 16 / 25 | +10 / 11 / 27 | +10 / 13 / 21 |
| drummer7 | -18,5 / 10 / 28 | -7 / 6,5 / 28 | -0,5 / 7,5 / 28 | -2,5 / 9,5 / 26 |

Il s'agit du support exclusif agrégé de chaque piste, différent des statistiques pondérées par attaque. La dernière fenêtre des trois prises est incomplète (fins 30535, 30714 et 30323 au lieu de 30720), même quand 64 cases nominales sont encore disponibles. Neuf fenêtres humaines complètes. Drummer7 touche brute 38 : 16 observations exclusives sur phase 4 (médiane -17,5, MAD 5,5), 16 phase 12 (-8, MAD 7) ; médianes locales de cette touche -21,5, -18,5, -10,5, puis -14,5 dans la queue. Pas d'inférence d'intention ou de stabilité corporelle.

## Support comparable

| Prises | Comparaisons non vides touche/fenêtre | Cases communes |
|---|---:|---:|
| 1/5 | 15 | 111 |
| 1/7 | 12 | 108 |
| 5/7 | 8 | 64 |
| Total | 35 | 283 |

Seules les trois fenêtres complètes de chaque prise participent à ce calcul. Les 283 rapprochements se recouvrent entre paires de prises. Par exemple, sur la touche 38, m. 1–4, drummer1 a 11 cases exclusives et drummer5 15 ; seules quatre sont communes. Les médianes non conditionnées de cette touche sont +22 et +10 ticks, mais sur les quatre cases communes +17 et +39,5 ticks. Les MAD communes sont 7,5 et 4,5. L'ordre des médianes s'inverse lorsque le support change : ne pas comparer des agrégats hétérogènes comme s'il s'agissait du même matériau. Drummer1/7 : trois cases communes sur touche 38 en m. 1–4 ; médianes +53 et -33 ticks ; vélocités non nécessairement comparables. Le rapprochement de phase et de touche brute n'établit pas une identité de timbre ou de geste, même si le corpus documente le même type de contrôleur.

## Horloge variable et contre-cas

- OCMUS-105 : 320 attaques, cinq tempos, tous les résidus de grille des profils agrégés sont nuls. Changer le tempo n'implique pas de microtiming.
- OMPRD-386 : 192 attaques ; charleston par fenêtres 0/0/0/+16 ticks, caisse 0/+16/0/+16, kick 0/0/+16/+16. Chaque fenêtre de ces couches a MAD 0 ; un déplacement constant n'est pas une dispersion interne. +16 ticks valent 571429/30 µs, environ 19,05 ms.
- MUSP-240 : PPQ2400, couche piste 3/canal 2 ; résidu -200 ticks aux dates 1600 (nominal 1800) et 102400 (nominal 102600). Le tempo passe de 909090 à 454545 µs/noire au tick 100800. Même résidu signé, -151515/2 µs avant et -151515/4 µs après, soit -75,7575 et -37,87875 ms. La différence est physique, conditionnelle au calendrier SMF ; cette subdivision n'est pas nécessairement une erreur de jeu.
- COND-217 : 54 attaques, trois tempos ; couche piste 1 sans résidu, piste 2 jusqu'à +58 ticks ; maximum physique 24166657/240 µs (~100,69 ms).

Recherche complémentaire dans 679 MIDI de cours et scores d'opéra existants, 62 fichiers à carte variable exploitable et signature explicite. Quatre couples à même résidu non nul et durée physique différente trouvés dans MUSP-240. Aucun intervalle de résidu traversant strictement un changement de tempo trouvé sur cette grille de double-croches et les régions /4 examinées ; l'intégration de ce cas est implémentée mais ne bénéficie pas d'un témoin positif de répertoire. Cette recherche n'est pas une preuve d'absence générale.

## Bilan

R09.a–c clos dans leur périmètre opérationnel : mesures robustes, profils de phase/touche et évolution locale sur les trois prises. R09.d : comparaisons natives à support égal de touche et position, mais pas de mesure d'identité de timbre ; conserver le palier 80 %. R09.e : conversion sous horloge variable positivement démontrée sur des résidus non nuls ; le cas d'un résidu chevauchant une frontière de tempo manque, donc palier 80 % plutôt que prétendre à une validation exhaustive. R09 est à 80 % ; le développement symbolique principal est en place, les limites de preuve restent R27/R32 et les frontières de tempo. Aucune qualité de groove, aucun P-center, aucune intention ni préférence d'écoute déduits.
