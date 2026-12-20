# M05–M06 — Rétrogrades maximaux, permutations temporelles et frontières indépendantes

Complément au [premier rapport](order-extents-execution.md). Deux noyaux nouveaux : `motif_long_order.py` (blob `627f9323eb837164c62144ca23dd395a5ba1d235`) et `motif_boundary_context.py` (blob `5b339eed9886b792aff88d4c734d6e823adc80d8`). Empreintes Git recalculées localement puis confirmées sur la branche. Aucun corpus modifié.

## M05 : rétrogrades maximaux et rythme

Pour chaque paire de départ/fin, recherche d'une correspondance contiguë disjointe, dans une même ligne ou entre lignes explicites. Les orientations R et RI et l'offset affine sont traités séparément sur hauteur chromatique, graphie diatonique et classes modulo 12. Trois bases de maximalité distinctes : hauteur seule ; hauteur et renversement des dates d'attaque sous rapport rationnel ; hauteur et réflexion exacte des intervalles de touche (les relâchements deviennent des attaques). Les extensions admissibles aux deux extrémités déterminent la maximalité. Aucun plafond de nombre d'attaques ; budgets de 8 millions de vérifications élémentaires, 30000 relations et 1 million d'attaques de preuve par axe, blocage explicite, pas de préfixe tronqué présenté comme exhaustif. Les symétries avec opérateurs directs sont conservées.

La permutation rythmique autonome indexe les multiensembles réduits de durées de touche et d'écarts d'attaque ; les ordres égaux ou exactement renversés sont écartés indépendamment sur chaque base. Les groupes d'occurrences de chaque valeur conservent les ambiguïtés ; une bijection arbitraire ne devient pas preuve. Le comparateur de permutation de hauteurs fournit en plus les groupes conjoints (hauteur transformée, durée proportionnelle), ainsi que les deux multiensembles rythmiques. Le rapport de proportions est déduit des sommes ; aucun choix de l'ordre des opérations, ni rattachement artificiel d'un écart à une hauteur. Fenêtres de 4–12 attaques par défaut, 60000 fenêtres, 250000 vérifications, 30000 relations, 1 million d'attaques de preuve. Polyphonie à ordre partiel hors contrat monophonique, à coordonner D09.

### Machaut — Rondeau 14, Ma fin est mon commencement

Source : transcription N. Nakamura, version 0.0.3 (2004), [partition en deux pages](https://s9.imslp.org/files/imglnks/usimg/1/1f/IMSLP200679-WIMA.b721-ma-fin.pdf), [notice du Canons Database](https://canons.org.au/catalog/1000000405?locale=en). Relevé manuel indépendant sur les deux pages : Triplum m. 1–20, Cantus m. 21–40, 60 attaques chacun, liaisons réunies, silences conservés et 8 unités de croche par mesure. Les autres portions et le tenor n'ont pas été relevés ; il ne s'agit pas d'une validation intégrale des trois voix. Pas de fichier MIDI téléchargé ni de redistribution de la partition. L'ordre des lignes dans le rapport est lexical (Cantus vers Triplum), pas historique.

| Axe | Hauteur | Dates d'attaque | Réflexion des intervalles | Total |
|---|---:|---:|---:|---:|
| Chromatique | 98 | 18 | 10 | 126 |
| Écrit | 311 | 38 | 11 | 360 |
| Classes | 100 | 18 | 10 | 128 |
| Total | 509 | 74 | 31 | 614 |

Une énumération indépendante de toutes les fenêtres admissibles puis élimination de celles extensibles a confirmé exactement les 614 tuples (départs, longueurs, signes, offsets, bases), sans écart. Le lien Cantus m.21–40 vers Triplum m.1–20 a 60 attaques, offset générique 0, signe +, rapport de réflexion des intervalles 1/1 ; le renversement des seules dates d'attaque échoue. 58 résidus chromatiques nuls et deux +1 : les deux do dièses du Triplum m.8 sont notés naturels au Cantus m.33 dans cette transcription. Il ne s'agit donc pas d'une égalité chromatique intégrale. Les deux grands fragments chromatiques de 34 et 22 attaques ont une réflexion exacte 1/1. Pas d'attribution de ces différences à l'auteur ou à une autre édition. Cette comparaison dépasse le précédent plafond de 32.

### Bach BWV 851 — recherche de rétrogrades et permutations

Partition Humdrum de David Huron, [BWV 851](https://github.com/humdrum-tools/bach-wtc-fugues/blob/master/kern/wtc1f06.krn), blob retourné `573e2113a30397d17acc760ec4b8b8ed22705d6e`. Trois spines avant la division terminale, m.1–42, 60480 ticks à 480 PPQ. Adaptateur de lecture des réciproques, liaisons réunies et horloges vérifiées aux barres. 225, 168 et 297 attaques, soit 690. Coordonnées transférées par flux de cinq octets par attaque ; empreintes FNV-1a vérifiées `e6b6259d`, `54d5d345`, `e6e750b4`. Le blob brut n'a pas été recalculé localement.

| Axe | Hauteur | Dates | Intervalles |
|---|---:|---:|---:|
| Chromatique | 1449 | 822 | 708 |
| Écrit | 4878 | 2571 | 2266 |
| Classes | 1482 | 822 | 708 |

Le premier plafond de 4 millions de vérifications a bloqué les axes chromatique et classes ; 8 millions a permis l'exécution complète des trois axes (environ 4 millions de vérifications chacun). Ces résultats sont des fenêtres locales, pas autant de rétrogrades musicologiquement établis ; l'exhaustivité indépendante a été vérifiée sur Machaut, pas sur ce grand relevé. La recherche rythmique bornée a été confrontée séparément aux cinq premières mesures : 351 fenêtres, 968 vérifications, 128 paires non triviales, dont 120 avec permutation des gates, 106 avec permutation des écarts d'attaque (recouvrement des catégories). Vérification indépendante des multiensembles et de l'inégalité avec ordre direct/inverse : aucune divergence. Exemple 11 attaques, alto ticks 4080–6720 et soprano 1920–4560, multiensemble des gates [120×7, 240, 480×2, 600], rapport 1 ; ordre ni direct ni inverse. Ce n'est pas à lui seul un motif commun.

## M06 : étendues aux frontières indépendantes

Le comparateur existant de fenêtres choisies est maintenant employé sur des limites provenant d'autres observations : grille métrique (MIDI) ou barres écrites (partition), intervalles entre arrivées cadentielles candidates, et fenêtres fournies explicitement avec rôle et provenance facultatifs. Par défaut une ou deux unités consécutives par fournisseur ; les bornes proposées par l'appelant peuvent être plus longues. Les lignes/runs ne sont jamais fusionnés, les gates traversant une frontière sont rejetées, aucun recadrage d'une note. Les limites de fenêtre, de run et du dernier relâchement restent distinctes. Têtes et queues sont indexées par invariants affines de hauteur et dates proportionnelles ; tous les candidats admissibles sont évalués par le comparateur existant. Les extrémités et attaques non appariées, les indices des tranches avant/après et les arrivées les plus proches sont gardés. Une même fenêtre peut avoir plusieurs témoins ; aucun rôle formel n'est déduit de leur nombre. Budgets 6000 fenêtres-lignes, 150000 vérifications, 20000 relations et 1 million d'attaques de preuve.

### Exécution sur BWV 851

Sur les 690 attaques précédentes, 436 tranches verticales reconstruites. Le fournisseur cadentiel existant (`cadential_relations.py`, fonctions tonales nécessaires copiées du dépôt) a produit une arrivée candidate au tick 49440. Le premier décodage local avait oublié le facteur 120 sur les durées, ce qui donnait zéro arrivée ; correction et réexécution complète avant toute validation. L'absence d'autres candidats ne démontre pas l'absence de cadences. Comparaison de fenêtres de une ou deux mesures, intervalles d'arrivées, sujet de 12 attaques et 7 fenêtres de longueur nominale aux départs documentés dans [MUTH-304, BWV 851](../../docs/courses/mcgill/MUTH-304.md#transfert--inversion-et-fins-modifi%C3%A9es-dans-bwv-851). Sept bornes raccourcies sont ajoutées comme hypothèses explicites d'étendue à partir des longueurs documentées ; elles ne sont pas des fins annotées indépendamment ni des frontières déduites. Les annotations n'entrent pas dans les critères de comparaison.

| Axe | Fenêtres retenues | Complètes | Extension | Troncature | Divergences | Total |
|---|---:|---:|---:|---:|---:|---:|
| Chromatique | 209 | 212 | 371 | 180 | 1221 | 1984 |
| Écrit | 209 | 590 | 1226 | 573 | 2641 | 5030 |

30 fenêtres-lignes rejetées pour gate traversante, 22 pour attaques insuffisantes, 12 pour absence ou multiplicité de runs. 7014 relations : vérification indépendante des hauteurs et dates par produits croisés, comptes d'attaques appariées/non appariées et disjonction des événements, aucun écart. Les deux axes et les têtes/queues se recouvrent. Pas de mesure de rappel des fenêtres libres.

| Départ documenté | Tête générique exacte sur 12 | Fenêtre nominale | Hypothèse de fin à la tête |
|---|---:|---|---|
| m.14 alto inversé | 9 | divergence | troncature relative |
| m.21 basse directe | 11 | divergence | troncature relative |
| m.22 soprano inversé | 11 | divergence | troncature relative |
| m.23 basse inversée | 11 | divergence | troncature relative |
| m.27 soprano inversé | 11 | divergence | troncature relative |
| m.29 basse inversée | 9 | divergence | troncature relative |
| m.34 basse directe | 10 | divergence | troncature relative |

Les sept têtes concordent avec le relevé indépendant cité dans MUTH-304 ; l'axe chromatique ne retrouve ici que deux de ces têtes nominales sur le périmètre retenu. Le cas m.21, dont la modification est reliée par Marlowe à la dominante et à la conduite du soprano, montre pourquoi une divergence de fin n'est pas synonyme de sujet tronqué. La comparaison des deux bornes distingue les preuves relatives, mais ne choisit pas celle que Bach ou l'auditeur entendrait. Le seul candidat cadentiel détecté ne suffit pas à décider des fonctions des sept modifications.

## Intégration et reste

Les noyaux partagés sont appelés dans `motif_family_context` et `score_motif_context`, observations distinctes et anciens rapports préservés. Les concepts existants sont étendus, pas de seconde base de connaissance. Le noyau de comparaison des fenêtres choisies exécuté localement est la section réutilisée de `motif_order_extents.py` ; adaptateur de lecture et reconstruction des tranches explicites. Les deux nouveaux fichiers ont été exécutés puis leur empreinte Git vérifiée. L'enrichissement conjoint dans le comparateur de permutations de hauteur et les wrappers complets n'ont pas été exécutés ensemble, ni la CLI ou la compilation globale du registre. Pas de CI, suites de tests ni génération de production. M05 est clos pour les opérations monophoniques exactes documentées, sous budgets ; M06 reste à 95 %, la fonction formelle autonome nécessitant des preuves formelles indépendantes supplémentaires, et non une simple étiquette cadentielle.
