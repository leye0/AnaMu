# R10 — Correspondances partielles entre couches, tenues et mouvement local

3 décembre 2026. Prolonge [placement relatif](interlayer-timing-execution.md), [performances humaines](performance-timing-execution.md), [R09](r09-local-dispersion-native.md) et R05. Sources : [OMPRD-386](../../docs/courses/berklee-online/OMPRD-386.md), apprentissage B (basse/kick et rôles complémentaires), déplacement du kit ; [OCMUS-105](../../docs/courses/berklee-online/OCMUS-105.md), rapport 3:2, linéarisation et phases ; [CM-343](../../docs/courses/berklee/CM-343.md), audit de gestes et limites physiques ; [OCOMP-250](../../docs/courses/berklee-online/OCOMP-250.md), ostinato, entrées et retard/appoggiature. Les exemples sont les témoins existants du dépôt.

## Opérations communes

`partial_layer_timing.py` : `exact_coincidences` conserve l'intersection et les différences de dates avec les identifiants de tous les membres de chaque groupe. `shared_date_slots` compare uniquement les créneaux de double-croches occupés par une date unique de chaque côté ; les choix équidistants et occupations à plusieurs dates sont exclus explicitement. Un accord simultané reste un groupe, jamais une bijection entre ses notes.

`partial_ordered` recherche les correspondances partielles monotones un-à-un entre groupes de dates, sous deux bornes inclusives proposées (1/8 et 1/4 de noire, 60 et 120 ticks à PPQ480). Deux objectifs séparés : cardinalité maximale seule, puis cardinalité maximale et somme minimale des écarts absolus. Les tables optimales préfixe/suffixe identifient toutes les arêtes appartenant à au moins une solution optimale, celles forcées dans toutes et les dates éventuellement ou nécessairement non appariées. L'union des arêtes possibles n'est pas nécessairement une solution réalisable conjointement. Pas de choix arbitraire de partenaire, pas de priorité imposée aux coïncidences dans l'objectif cardinalité seule. Au-delà de 65 536 cases de programmation dynamique, abstention explicite pour cette comparaison. Les anciennes correspondances ordinales et translations demeurent indépendantes. Les écarts en microsecondes utilisent l'horloge exacte de R09 si disponible ; la proximité n'est pas une norme perceptive.

`pitched_layer_evidence` balaie les attaques/relâchements en retenant les tenues strictes (attaque < date < relâchement), y compris à travers une barre. `held_against_attacks` constate une attaque d'une couche pendant une tenue de l'autre indépendamment d'un appariement de dates ; une couche sans attaque locale mais réellement tenue peut participer. Les mouvements de hauteur entre attaques singleton consécutives, sans chevauchement antérieur à la nouvelle attaque, contextualisent les arêtes forcées. Ces mouvements peuvent être stationnaires, de même sens, opposés ou obliques ; ils ne constituent pas une reconstruction de voix. Le contexte de hauteurs est limité à GM1 déclaré hors canal 9 et aux relâchements fiables pour les tenues/mouvements. Pour le canal 9, les touches brutes restent des partitions même sans mapping déclaré. L'identité de geste est explicitement non résolue.

`partial_layer_contexts` est intégré à `rhythmic_context` avec le concept existant `rhythm.interlayer_timing`. Le périmètre des appariements est la mesure complète explicite, sans présumer la pulsation perçue ; une correspondance traversant une barre reste hors périmètre. Le même évaluateur permet de confronter des réalisations proposées, sans génération ou prescription de proximité.

## Exécution native et intégrale

[Run 47157399589](https://github.com/leye0/AnaMu/actions/runs/47157399589), job 144435095281, commit `9063d4cca1daa80d8a7cc625054dd66d12dc9317`, succès. Blob exécuté `partial_layer_timing.py` : `6b75a0ea3a1856df487b9cbbb93339c31c1b1859`. Python 3.12, paquet natif installé sur checkout, `python analysis/validation/r10_native.py` appelle `read_midi` et `rhythmic_context`. Les journaux JSON ont été récupérés et examinés. Le premier run [47157161240](https://github.com/leye0/AnaMu/actions/runs/47157161240) avait réussi avant l'ajout des relations de tenue indépendantes.

Le workflow commun [47157155979](https://github.com/leye0/AnaMu/actions/runs/47157155979) a également réussi ses cinq commandes de référence, y compris analyse générale MTE-1221 (64 attaques, 836 observations). Le blocage de contrat contrapuntique rencontré lors de R05–R09 ne se reproduit plus sur cette base main ; ce chantier n'a pas modifié le contrat. **CLI intégrale R10** : [run 47157514650](https://github.com/leye0/AnaMu/actions/runs/47157514650), job 144435495729, commit `e59de1af131f1998eef590d465c9765461ddbf22`, demande `analysis/validation/requests/rythme-r10.json` ; quatre commandes `analyse`, toutes code 0 avec rapports produits. Journaux examinés, pas de prétention à avoir lu l'intégralité des artefacts.

| Entrée CLI | Attaques | Observations tous domaines | Temps |
|---|---:|---:|---:|
| Basse/kick | 168 | 438 | 1,467 s |
| Trois phases 3:2 | 60 | 262 | 0,766 s |
| Retard/appoggiature | 15 | 204 | 0,615 s |
| Drummer1 (mapping inconnu) | 324 | 381 | 1,167 s |
| Total | 567 | 1285 | |

Aucun nouveau morceau, suite de tests ou modification de CI existante.

## Résultats du parcours musical natif

| Entrée | Attaques | Contextes de couches |
|---|---:|---:|
| OMPRD-386/basse-kick-alignement-anticipation-retard.mid | 168 | 72 |
| OCMUS-105/contre-rythme-3-2-trois-phases.mid | 60 | 12 |
| OCMUS-105/contre-rythme-3-contre-2-linearise.mid | 36 | 8 |
| OMPRD-386/microtiming-avec-basse-fixe.mid | 256 | 96 |
| GMD drummer1 | 324 | 323 |
| GMD drummer5 | 334 | 259 |
| GMD drummer7 | 254 | 150 |
| OCOMP-250/retard-appoggiature.mid | 15 | 12 |
| CM-221/trois-voix-une-descente.mid | 184 | 192 |
| MUTH-304/sujet-complet-ou-amorce.mid | 45 | 5 |
| CM-343/deux-percussionnistes-hocket-vers-simultaneite.mid | 64 | 8 |
| Total | 1740 | 1137 |

2790 observations du détecteur rythmique natif (tous mécanismes). 426 dates partagées et 5758 dates exclusives dans les comparaisons par paires de couches, 769 correspondances de créneaux partagés, 28 créneaux exclus. Les mêmes attaques sont réutilisées par plusieurs comparaisons, pas 5758 attaques distinctes. 892 contextes à nombres de dates différents (y compris couche tenue sans nouvelle attaque). À borne 1/4 et objectif raffiné : somme des cardinalités maximales 1011, 1006 arêtes forcées, 1016 arêtes possibles, cinq contextes à optima non uniques, 15 dates ambiguës, minimum total de 4588 dates non appariées. La borne modifie la cardinalité dans 165 contextes ; la minimisation de distance modifie le nombre d'arêtes forcées dans 88. Ce ne sont pas des scores de coordination.

### Relations rythmiques et contre-cas

- Basse/kick, couches [1,9,36] et [2,0,-1] : aux ticks de début 0, 7680, 15360 les lags forcés (basse moins kick) sont [0,0], [0,-120], [0,+60]. Les cardinalités à bornes 60/120 sont [2,2], [1,2], [2,2]. Dans le deuxième bloc, comparer la basse au charleston [1,9,42] change la question : attaque basse tick 8520 (`track:2:event:20`) exactement entre 8400 (`track:1:event:107`) et 8640 (`track:1:event:109`). La première paire du bloc, tick 7680, est forcée, mais la deuxième est ambiguë ±120 ticks (±125 ms). Deux paires maximales, trois arêtes possibles, une forcée ; six dates de charleston au minimum restent non appariées.
- OCMUS-105, flux 2 et 3 : blocs de quatre mesures, départs 0, 5760, 11520 ; coïncidence exacte par mesure 1,1,0 ; dans le dernier bloc, deux rapprochements à +120 et -120 ticks sont forcés sous borne 120 mais aucun sous borne 60. Une proximité n'annule pas la différence entre 3 et 2 flux d'attaques.
- GMD drummer1, mesure [1920,3840) : touche brute 38 à 2047, touche 42 à 1933 et 2161. Deux lags égaux en valeur absolue, -114 et +114. Les autres trois arêtes de cet optimum sont forcées ; ni le premier choix ni la qualification de l'instrument réel ne sont imposés. Les trois prises humaines (912 attaques) donnent ensemble 20 exclusions de créneaux ; aucun geste humain ni timbre réel n'est identifié.
- CM-343, le hocket puis la simultanéité donnent 16 dates partagées et 32 exclusives au total sur huit contextes. Une alternance de sources ne démontre pas le nombre de percussionnistes.

### Contexte polyphonique

183 contextes de hauteur sur arêtes forcées ; 31 mouvements de même sens, 10 opposés, 79 deux stationnaires, 49 obliques, 14 sans classification. 293 relations indépendantes attaque contre tenue, dont 280 dans CM-221, 10 dans OCOMP-250 et 3 dans MUTH-304. Dans OCOMP-250 à 1920, la basse `track:1:event:4` et la partie intérieure `track:2:event:4` attaquent pendant la tenue de `track:3:event:4` (F65, attaque à 480). Aucun appariement d'attaque avec la couche supérieure n'est possible dans cette mesure sous les deux bornes proposées ; pourtant la relation contrapuntique est explicite. À 2400, la résolution `track:3:event:6` attaque pendant les tenues des deux parties inférieures. À 5760, dans l'appoggiature, la basse descend de cinq demi-tons tandis que la partie supérieure monte de cinq : mouvement opposé entre attaques singleton. La tenue n'est pas confondue avec une réattaque. Les interprétations harmoniques restent celles des relations contrapuntiques existantes ; la proximité ne suffit pas à établir une unité motivique ou un geste commun.

## Bilan

R10.a–d clos dans le périmètre de dates explicites, correspondances ordinales, créneaux partagés et appariements partiels monotones avec exclusions et alternatives. R10.e renforcé par les relations de tenue indépendantes et le contexte local de hauteur sur trois témoins polyphoniques ; la preuve d'identité de voix/gestes, au-delà des commandes, requiert notation ou contexte interprétatif, donc 80 %. R10 global à 80 %. La CLI intégrale fonctionne désormais sur les quatre témoins demandés ; preuve utile pour R32, sans prétendre valider tout le moteur ni tout le répertoire.
