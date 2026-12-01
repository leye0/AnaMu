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
