# Variantes notées et amorces — BWV 846

Analyse locale du relevé externe [wtc1f01.krn, humdrum-tools/bach-wtc-fugues](https://github.com/humdrum-tools/bach-wtc-fugues/blob/master/kern/wtc1f01.krn), cité dans MUTH-304. Blob Git recalculé `3070752d4acc73f654f21e44ce11b4c9831e07b9`, SHA-256 `182bfc7a05c759b4a327879a362672f9e4fb6b3128ba218ac5ea8d104c6e99ce`. L'encodage externe n'est pas redistribué. Exécution Python du lecteur `kern_io.py` (blob `a60552934b0eba5f2565c32fbe12c3901e3b4999`), du comparateur `notated_entry_relations.py` (blob `f85a3204c433c170b5b3ff8c53bbbd13ecb76057`) et du parcours `score_entries.py` (blob `03d89d192e9d2525437e7488f5adf4ecd24b4aa6`). Réutilisation de `entry_prefix` du module subject_relations (blob `7b1af8aebb9e1b07169508e2701c9b8726174b16`) et de la fonction existante de recouvrement des intervalles. Les trois branches alternatives de lecture sont réduites au sic; les liaisons ne sont pas réattaquées. 27 mesures, 51840 ticks (480 par noire), 732 attaques monophoniques et deux attaques dans un accord-barrière terminal. Les fenêtres complètes comparables sont 680, non 682 comme dans le relevé documentaire qui n'excluait pas ce dernier accord de la même manière.

Le seul choix d'étendue est la référence indiquée dans MUTH-304 : 14 premières attaques de l'alto (spine:3), à partir du tick 240. Le balayage ne reçoit ni les départs attendus ni le total attendu.

| Catégorie de comparaison retenue | Nombre |
|---|---:|
| Transpositions chromatiques strictes, référence incluse | 15 |
| Graphie diatonique, rythme d'attaques strict | 6 |
| Graphie diatonique, tête allongée de 240 ticks | 1 |
| Total des entrées complètes candidates | 22 |
| Préfixes seuls (au moins trois attaques) | 38 |

Répartition des entrées complètes : basse 4, ténor 7, alto 7, soprano 4. Les 22 départs concordent avec les positions du relevé documenté dans MUTH-304. Les sept variantes non strictes se trouvent à m. 10 temps 4,5 (alto), m. 12 temps 1,5 (ténor), m. 17 temps 1,5 (ténor), m. 17 temps 3 (basse, tête allongée), m. 19 temps 1,5 (ténor), m. 19 temps 2,5 (alto) et m. 21 temps 3,5 (ténor). Les résidus chromatiques par attaque, différences de durée, et premières divergences sont conservés; les graphies ne sont pas déduites d'une gamme.

Les amorces de 10 attaques à m. 14 (ténor) et 7 à m. 15 (soprano) restent incomplètes. Quatre attaques à m. 24 (soprano) ne sont pas comptées comme sujet entier. Les 38 amorces sont un ensemble de candidats de recherche, pas 38 entrées thématiques confirmées. La comparaison des chevauchements retrouve 15 paires retardées de deux entrées complètes et 46 paires entre entrée complète et amorce candidate; ces nombres ne sont pas des comptes de strettes. L'identité du sujet n'est pas inférée, la fonction de réponse tonale n'est pas prouvée et les ornements ne sont pas réalisés.

Le parcours Python complet `analyse_score_entries` a été exécuté et le rapport JSON sérialisé. La commande CLI est raccordée mais l'ensemble de la CLI et la compilation globale des connaissances n'ont pas été exécutés dans cette copie partielle. Les relations de hauteur et de rythme peuvent être réutilisées pour évaluer des variations de sujet en composition; aucun générateur, changement CI ni suite de tests.
