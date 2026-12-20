# Indexation exacte des réécritures motiviques combinées — M07/M08

Suite du [contrat et des exemples musicaux](combined-rewrites-execution.md), sans changement du critère musical. Noyaux exécutés : `motif_rewrite_index.py` blob `d6522f45fc9ece7471b58ccc4dd5cf490bf38ce1`, `motif_rewrites.py` blob `dfd8beea3f6ecb19335a8227aa9192b26ec41e45` (contrôle de forme de la plage ajouté après la comparaison des partitions ; aucun changement dans la route valide, exécution MIDI ultérieure). Ancien noyau : `11a341a963da6c032f90231ec80813a4bffe430b`.

## Preuve du filtrage

Pour une référence de dates relatives strictement croissantes d, une cible de dates t et une échelle p/q positive, une origine entière o (en unités de 1/q tick) reçoit un vote pour chaque couple vérifiant q*t - p*d = o. Puisque les deux listes de dates sont strictement croissantes, le nombre de votes est exactement le nombre de dates appariées à cette origine. Tout appui conjoint appartient à ces dates ; une origine sous le maximum du minimum d'appuis et du plafond de la couverture de référence est donc impossible. Le filtre ne sélectionne aucune hauteur et ne présume aucune frontière. Il conserve tous les appuis d'une hypothèse à plusieurs offsets comme ceux d'une hypothèse globale.

L'histogramme épars compte les votes entiers. Le parcours dense représente les origines sur le réseau entier de pas pgcd des p*d et des q*(t-t0), à partir de q*t0-p*ddernier. Un masque des dates cibles, décalé pour chaque date du modèle, vote en parallèle sur les positions ; les plans binaires additionnent les votes sans arrondi. Un comparateur bit à bit extrait exactement les compteurs supérieurs ou égaux au seuil. Le mode dense est choisi sous plafond de largeur (262144 bits par défaut) et estimation de coût inférieure au mode épars. Les deux produisent les mêmes origines triées. Le cache LRU (100000 unités d'éléments par défaut) porte uniquement sur les dates, p/q et le seuil ; il ne mémorise jamais un verdict de hauteur, durée, disjonction ou contexte. Les coûts d'indexation et de grille sont comptabilisés en unités abstraites, pas en instructions machine ni en temps CPU.

Pour les limites, un événement partagé au sein du noyau d'appuis interdit toutes les fenêtres. Sinon les événements partagés les plus proches de chaque côté et la longueur maximale entière imposée par la couverture bornent exactement les fenêtres. On émet les mêmes couples dans le même ordre ; aucune limite admissible n'est supprimée. Le reste de la description, y compris tous les DAG et gates, est inchangé.

Le plafond fixe de 64 membres est retiré. Un plafond optionnel reste possible. Une plage demi-ouverte explicite [début,fin) adresse la liste des membres admissibles (familles fermées d'au moins huit attaques, ordre du rapport et de ses membres). Les champs `eligible_reference_count`, `reference_slice`, `whole_reference_scope` et `reference_scope_complete` distinguent étendue demandée et achèvement de toute l'étendue. Un blocage ne livre pas de relations partielles comme si elles étaient exhaustives. Les limites de cartes (désormais cartes ayant assez de dates), de travail, de relations et de preuves restent en vigueur. Dans les features score/MIDI, `motif_rewrite_reference_slices` associe un axe à une plage ; `analyse_score_motifs(...,rewrite_reference_slices={'diatonic_index':[0,16]})` transmet cette plage au nouveau mécanisme, et l'autre axe reste dans sa portée ordinaire. Ce nouvel argument API n'ajoute pas d'option CLI.

## Exécution sur BWV 851 intégrale

Source : [BWV 851, Humdrum](https://github.com/humdrum-tools/bach-wtc-fugues/blob/master/kern/wtc1f06.krn), blob retourné `573e2113a30397d17acc760ec4b8b8ed22705d6e`. Toutes les mesures, trois voix, 225/168/297 attaques (690 au total), horloges de fin 60480 ticks ; réciproques et liaisons extraites par un lecteur indépendant aux barres synchronisées, puis transférées et contrôlées par empreintes FNV-1a `1d7d8931`, `6dfae34f`, `83184ca`. Le blob de partition brut n'a pas été recalculé localement. Les familles strictes ont été reconstruites indépendamment suivant les signatures affines de `motif_discovery`, la disjonction des occurrences et la fermeture par inclusion immédiate ; 34 familles chromatiques (121 membres), 57 diatoniques (257 membres), longueur 8–32 attaques admissibles. Ce n'est pas l'exécution du module de découverte natif complet. Tranches verticales calculées à partir des 690 attaques. Aucun modèle thématique fourni.

Vérification indépendante des dates : 51 profils de dates distincts réunis sur les deux axes, 3 lignes, 4 échelles (1/2, 1, 2, 3/2), soit 612 comparaisons par intersection de dates brute. Toutes les origines sont identiques avec vote dense et vote épars forcé. À partir de tous les membres et trois échelles par défaut, 1 964 748 cartes auraient été parcourues auparavant ; 579 966 franchissent le filtre (−70,48 %).

Comparaison intégrale du contenu des relations de l'ancien et du nouveau noyau exacts, par plages contiguës de 16 références au plus. L'ancien noyau est appelé directement avec les mêmes références et des budgets élargis. Nouveau noyau par plages avec budgets ordinaires. Comparaison Python des listes de dictionnaires complètes (ordre compris), pas seulement des totaux.

| Axe | Références | Relations globales | Relations segmentées | Frontières | Appuis | Omission et ajout |
|---|---:|---:|---:|---:|---:|---:|
| Chromatique | 121 | 4312 | 403 | 15555 | 28778 | 1134 |
| Diatonique | 257 | 18582 | 7002 | 107845 | 172703 | 9382 |
| Total | 378 | 22894 | 7405 | 123400 | 201481 | 10516 |

30 299 relations intégralement identiques, aucune divergence. Ce sont des hypothèses conditionnelles qui peuvent recouvrir les mêmes événements, pas un décompte d'identités motiviques.

| Axe | Cartes avant | Cartes après | Unités de travail avant | Unités après |
|---|---:|---:|---:|---:|
| Chromatique | 617186 | 183454 | 9506344 | 2704533 |
| Diatonique | 1347562 | 396512 | 29615346 | 7536661 |
| Total | 1964748 | 579966 | 39121690 | 10241194 |

Les unités abstraites sont définies différemment pour le parcours dense et épars, le travail de cache et les frontières ; réduction comptable de 73,82 %, non une mesure de temps d'exécution. Les deux versions avaient les mêmes bornes musicales et mêmes données. Sans plages, le nouveau parcours chromatique se termine aux budgets par défaut : 121 références, 183454 cartes, 2617612 unités de travail, 4715 relations. L'axe écrit complet bloque encore sur le budget de travail de quatre millions (132855 cartes examinées au blocage, aucune relation annoncée exhaustive). Ses 257 références ont toutes été traitées par les 17 plages explicites de l'exécution ci-dessus ; l'agrégation a été réalisée hors API. Les rapports de plages ne prétendent pas avoir exécuté le reste de la portée.

Deux MIDI pédagogiques existants (lecture mido, blobs vérifiés : MUCO-242 `d5fc583485675ca0bf23499b830d9782dbc78ce3`, 46 attaques ; CM-221 `7c0df1958e99a1fc888e1013e26c273e2545057f`, 14 attaques), références libres de 5/8/12 attaques tous les quatre départs, minimum trois appuis, quatre échelles dont 3/2 : 127 et 1 relations respectivement. Listes intégralement identiques avant/après, également avec cache désactivé et vote épars imposé. Cartes 12375→4060 et 589→85. Pas de découpage aux silences étendus dans cette adaptation locale.

## Limites restantes

Cette optimisation ne démontre pas que les résultats sont tous des transformations intentionnelles. Les annotations indépendantes de frontières et de jointures restent à enrichir ; les échelles non uniformes combinées aux omissions/substitutions ne sont pas encore prises en charge. M07/M08 restent ouverts à 95 %. Noyau et adaptateur de plages exécutés ; wrappers d'analyse complets, CLI et validation globale du registre non exécutés. Pas de nouvelle suite de tests, modification de CI, du corpus ou génération de composition.
