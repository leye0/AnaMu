# R08 — Clôture des projections de grille et préservation des attaques

3 décembre 2026 UTC. Sources : [OPERC-160](../../docs/courses/berklee-online/OPERC-160.md), « Trois batteurs, le même motif à 105 BPM », « Écoute à l’aveugle : conserver le placement ou le quantifier ? » ; [OMPRD-386](../../docs/courses/berklee-online/OMPRD-386.md), apprentissage A (quantification, placement, dynamique, subdivision distincts). Les deux adaptations sont des comparateurs AnaMu fondés sur Groove MIDI Dataset (Google Magenta, CC BY 4.0), pas des devoirs du cours. La troisième entrée est une prise humaine non adaptée.

## Intelligence commune

`grid_projection` calcule les cibles rationnelles les plus proches, leurs déplacements signés, les alternatives équidistantes et les collisions possibles/forcées de même piste/canal/touche. Les attaques restent intactes. Une simultanéité déjà présente n'est pas une collision nouvellement créée. Les alternatives sont évaluées conditionnellement ; une collision possible localement ne constitue pas une solution globale de quantification. `grid_resolutions` expose les erreurs et conflits pour les divisions 2,3,4,6,8 sans sélectionner une grille par minimisation brute. `compare_projections` permet de comparer deux réalisations explicitement apparentées par ordre intra-source/touche avec séquence de vélocités identique et sans dates identiques dans cette partition ; sinon abstention. Il distingue déplacements, cibles, risque et durée de touche conservée, sans assimiler cette correspondance conditionnelle à une identité de geste. Aucun moteur de génération ni modification de MIDI.

Les alternatives de résolution sont intégrées au détecteur existant via `performance_timing_observations`, avec la même région /4 explicite. Le noyau est réutilisable sur toute grille rationnelle positive, y compris pour évaluer une réalisation proposée. Les concepts existants `rhythm.performance_timing_profile`, `rhythm.grid_residual` et `rhythm.subdivision_alternatives` fournissent le cadre académique commun.

## Exécution musicale

MIDI récupérés via GitHub, base64 reconstruits localement, SHA-1 de blob Git vérifiés. Lecture mido des attaques et relâchements FIFO (adaptateur local, identifiants piste/événement conformes au lecteur natif). Module Python effectivement exécuté, blob `cc4553910e38abc4c64905b8688f2afb88b28821`, primitive nearest_grid du moteur ; CLI et détecteur intégral non exécutés. Trois fichiers, 752 attaques relues (498 dans les adaptations, 254 dans la prise humaine). Pas de nouvelle musique ni suite de tests.

| Entrée | Blob Git | Attaques |
|---|---|---:|
| OPERC-160/gmd-grille-1.mid | 68e60886d40d5310ae4838941ff8554321452f89 | 249 |
| OPERC-160/gmd-grille-2.mid | b28b14c865873b0127ff8d72a35a908f051114e7 | 249 |
| OPERC-160/gmd-groove2-drummer7.mid | 1c5b9437e3b4c159d533922f4d882da21db104d2 | 254 |

Les deux adaptations : 480 PPQ, 4/4 au tick 0, tempo 571429 µs/noire, 169 frappes et 80 notes d'accompagnement chacune. La comparaison apparie les 249 notes selon le contrat, aucune source exclue, 249 durées égales. Les 140 frappes déplacées atteignent toutes leur cible unique à 120 ticks ; 27 frappes non déplacées restent hors grille et appartiennent exactement aux groupes de collision possibles ; deux autres frappes étaient déjà sur grille et ne bougent pas. Les 80 notes d'accompagnement restent à leurs dates. Aucune simultanéité de même source/touche n'existe dans les deux adaptations. La projection naïve de chacune vers les doubles-croches produirait douze nouveaux groupes de collision forcée ; le fichier B les évite en conservant les 27 frappes. Cette lecture retrouve les nombres documentés par le cours sans utiliser ses annotations dans le calcul.

| Divisions par noire | A : exactes / équidistantes | A : moyenne absolue (ticks) | A : collisions possibles / forcées | B : exactes / équidistantes | B : moyenne absolue (ticks) | B : collisions possibles / forcées |
|---:|---:|---:|---:|---:|---:|---:|
| 2 | 1 / 1 | 7364/169 | 23 / 23 | 103 / 39 | 6586/169 | 33 / 12 |
| 3 | 1 / 0 | 6572/169 | 20 / 20 | 60 / 43 | 6308/169 | 21 / 10 |
| 4 | 2 / 0 | 3026/169 | 12 / 12 | 142 / 0 | 848/169 | 12 / 12 |
| 6 | 1 / 1 | 2882/169 | 10 / 10 | 103 / 39 | 2140/169 | 7 / 5 |
| 8 | 2 / 3 | 2172/169 | 7 / 7 | 142 / 0 | 28/13 | 4 / 4 |

Ces valeurs portent sur les 169 frappes de chaque adaptation. La résolution 8 réduit encore le résidu sans démontrer une notation à la triple-croche. La résolution 2 de B produit 39 équidistances : être quantifié selon une grille ne signifie pas être non ambigu sur une autre. La prise humaine 7, sans mapping GM : divisions 2/3/4/6/8, exactes 5/3/8/5/8 sur 254 ; équidistantes 3/2/0/3/1 ; collisions possibles 10/14/1/0/0, forcées 8/13/1/0/0. Ne pas déduire d'une absence de collision que la résolution est musicalement appropriée.

## Clôture

R08.a–e couverts pour le périmètre opérationnel documenté : résidus signés conditionnels, équidistances et collisions sans fusion, projection hypothétique réversible au sens où les observations originales sont conservées, comparaison A/B sur deux adaptations attestées et alternatives de résolution sur une prise humaine. Complète les trois prises du [rapport performance](performance-timing-execution.md), les [subdivisions](subdivision-alternatives-execution.md) et les [trajectoires de phase](r02e-phase-trajectories-execution.md). Les écarts de placement, le risque de collision et la qualité musicale sont distincts. Les attaques sont observées, les projections ne sont pas réalisées ; pas de résolution globale de contraintes d'exécution, de reconstruction de notation, de qualité du groove ou d'intention. Ces questions restent R06/R07/R09/R25/R27/R31/R33 ; validation CLI intégrale R32. R02.e reste ouvert : la preuve d'une dérive continue contrôlée et les correspondances flottantes ne sont pas fournies par ces deux adaptations.
