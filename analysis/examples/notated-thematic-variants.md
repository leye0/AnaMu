# Inversion, tête longue et jointure interne — BWV 851

Exécution Python de `analyse_score_entries` sur [BWV 851, encodage Humdrum externe](https://github.com/humdrum-tools/bach-wtc-fugues/blob/master/kern/wtc1f06.krn), blob Git recalculé `573e2113a30397d17acc760ec4b8b8ed22705d6e`, SHA-256 `b20108bc4a75b58478925b7b46277cc98682f95ab15bc707d532f222c7780331`. La partition n'est pas redistribuée. Source musicale : [MUTH-304, transfert BWV 851](../../docs/courses/mcgill/MUTH-304.md), blob `f012680664ed3da8fdad970b52e66f04e1723133`, et son relevé externe des 17 départs. Le seul modèle fourni est constitué des douze premières attaques de la spine 3; aucun départ attendu n'est fourni à la recherche.

Le lecteur antérieur (blob `04a4f10f681fb28388bb2fae0a66d796325a49f9`) échouait réellement sur `(16d`. L'acceptation des parenthèses initiales ne change pas le traitement des liaisons de durée. Le nouveau lecteur conserve 694 attaques isolées et 24 notes d'accords, soit 718 attaques écrites, 44 mesures et 63360 ticks. Les deux rapports JSON du parcours avec et sans variantes ont été sérialisés localement.

| Mesure, temps | Partie | Tick | Relation | Positions affines initiales |
|---|---|---:|---|---:|
| 8, 1,5 | soprano | 10320 | directe, une jointure | 5 + 7 |
| 14, 1,5 | alto | 18960 | inversée | 9/12 |
| 21, 1,5 | basse | 29040 | directe | 11/12 |
| 22, 1,5 | soprano | 30480 | inversée | 11/12 |
| 23, 1,5 | basse | 31920 | inversée | 11/12 |
| 27, 1,5 | soprano | 37680 | inversée | 11/12 |
| 29, 1,5 | basse | 40560 | inversée | 9/12 |
| 34, 1,5 | basse | 47760 | directe | 10/12 |

Les neuf entrées intégrales antérieures (quatre chromatiques et cinq fondées sur la graphie), 33 préfixes ordinaires, 667 fenêtres nominales, trois groupes de recouvrement d'entrées complètes, sept intervalles sans entrée complète, 443 sonorités et une arrivée harmonique candidate restent strictement identiques : les trois observations antérieures sont égales entre les deux rapports. L'observation supplémentaire retrouve les huit départs manquants du relevé, et aucun autre. Le résultat est donc neuf correspondances intégrales et huit départs apparentés, non 17 sujets complets.

À m. 8, les douze dates relatives sont conservées. Les résidus diatoniques valent zéro aux cinq premières positions puis +2 aux sept dernières; un seul intervalle générique change à la jointure. À m. 22, la dernière hauteur diatonique correspond encore, mais sa date est retardée de 120 ticks; la tête reconnue s'arrête à 11 attaques. Parmi les cinq têtes inversées, seule celle de m. 14 est une inversion exacte en demi-tons sur sa portion reconnue. Le noyau `compare_realizations` est réutilisé pour cette distinction. À m. 34, une tête directe de dix attaques contient l'arrivée compatible avec les critères de cadence authentique parfaite vers sol mineur (tick 49440, mesure 35), sans que la fonction de la tête ni la clôture soit établie. Quatre des huit départs partagent une plage avec une entrée intégrale d'une autre spine.

Les mécanismes restent paramétrés, indépendants de l'œuvre et réutilisables pour évaluer une réalisation compositionnelle. Le seuil de 3/4 et les cinq attaques de chaque côté proviennent de la fiche; ce n'est pas une validation hors échantillon. Aucune séparation de voix dans un accord pour cette route, ni réécriture rythmique interne, ni attribution d'une fonction formelle. La relation de deux segments ne doit pas être assimilée à une identité intégrale. Une option absente conserve l'ancienne route.

Empreintes Git des quatre modules modifiés effectivement exécutés : `kern_io.py` `f193f45e23c770fdfbed1cd486b12b5447a417c1`, `grouped_entry_relations.py` `4964833478a2e6acf760435244ff89b1dbb82bc2`, `score_entries.py` `6937e38cf4ee391b7c8b58bbcded72ab8d9253ee`, `thematic_variants.py` `fd378b269e22cade93ec84371aaa242cc2ff1c92`. Le noyau mélodique exécuté est le blob `00dd0e35bd61ec9d2bd28169dfb6b12569c0bf35`. La CLI globale, la compilation des connaissances et les autres fugues ne sont pas exécutées dans cette livraison. Aucun test ni modification CI.


## Transfert sans modification du mécanisme : BWV 850 et BWV 855

Exécutions Python de `analyse_score_entries` avec et sans `thematic_variants=True`, attaques groupées et variantes terminales activées dans les deux cas. Les trois observations préexistantes sont strictement égales entre les deux parcours pour chaque partition. Rapports JSON sérialisés localement, partitions non redistribuées. Code exécuté : mêmes modules que ci-dessus, intégrés dans 6a7c83ad513f92b10568a7c632553b74a36830fa. Les empreintes Git des deux entrées reconstruites correspondent à celles annoncées par GitHub.

| Partition et référence explicite | Attaques écrites | Fenêtres complètes | Entrées complètes | Candidats supplémentaires à 3/4 |
|---|---:|---:|---:|---:|
| [BWV 850](https://github.com/humdrum-tools/bach-wtc-fugues/blob/master/kern/wtc1f05.krn), spine:1, 13 attaques | 780 (778 isolées + 2 membres d'accord) | 731 | 11 (9 chromatiques, 2 diatoniques) | 1 |
| [BWV 855](https://github.com/humdrum-tools/bach-wtc-fugues/blob/master/kern/wtc1f10.krn), spine:2, 25 attaques, réponse spine:1@0 | 810 | 762 | 8 (6 chromatiques, 2 diatoniques) | 0 |

Blobs des partitions : BWV 850 `6601028e786bf099442f79b54ab49c1b19675361`, SHA-256 `a3a57b1bcb0bd368c2e3f354f1f5ac71af49d33e1b67f628ab943807ed86c824` ; BWV 855 `6ec5b778119d4689cde852dd43cfe7bbccb39fa6`, SHA-256 `8224588491a18facce46f7a9e852cd23ba8d19c6de2ea0960a3ba8f32f06d821`.

BWV 850 : le départ supplémentaire est au soprano (spine:4), m.20 temps 1, tick 36480, ligne 363, reprise directe 10/13. Le départ m.11 à la basse (tick 19200, ligne 199) ne franchit pas le seuil de 10. Une exécution directe de `scan_thematic_variants` à 8/13, sans changement du code, produit 24 départs candidats au lieu d'un ; ils ne sont pas tous des reprises thématiques établies. Le rapport intégré conserve 12 candidats d'arrivée écrite.

BWV 855 : le seuil de 19/25 ne signale pas le fragment de m.39. Une exécution directe de la même opération à 1/2 fournit un seul départ supplémentaire au soprano (spine:2, tick 54720, ligne 510), 13/25, compatible avec les deux patrons et compté une fois. Le rapport intégré conserve quatre groupes de recouvrements et aucune arrivée écrite candidate ; cela ne prouve pas l'absence d'arrivées harmoniques.

Les deux transferts concordent avec les exemples MUTH-304 sur les têtes longues et le départ trompeur. Un seuil unique est donc une stratégie de recherche, non une définition de l'identité thématique. Les fragments plus courts nécessitent un contexte discriminant indépendant (accentuation, texture, organisation motivique, etc.) ; ne pas abaisser globalement le seuil au seul bénéfice de BWV 855. Ces cas étaient documentés dans la fiche et ne constituent pas une validation aveugle. Aucune modification de la CLI, de la CI ni suite de tests dans ce complément ; pas de compilation intégrale des connaissances.
