# M18 — Appuis motiviques, réharmonisation, tensions et destinations

## Savoir et opération commune

Sources : MUCO-242 et CM-221, [alignements internes](motif-internal-alignment-execution.md) ; MUTH-304, [variantes de sujet et fragments](native-rewrite-reduction-closure.md) ; MTE-2316, OLART-233 et HR-211, [réharmonisation](reharmonization-execution.md). Le noyau réutilise les lectures de fond de melodic_harmony (D01), les arrivées de cadential_relations et les épisodes/arrivées contrapuntiques D02. Il ne réimplémente ni accords, ni tonalités, ni règle de cadence.

Les familles strictes, les réponses complètes à un modèle et les réécritures combinées ou segmentées fournissent les paires d'appuis exactes. Le noyau déduplique les paires dans chaque rapport, conserve leurs liens aux relations sources et compare chaque gate sur une coordonnée fractionnaire rationnelle. Toutes les frontières de fond rencontrées sont retenues. Le fond exclut la ligne cible, sans inventer des voix à l'intérieur d'un accord. Le contexte distingue sonorité complète et fond, présence/absence du fond, classe de hauteur relative, basse et registre relatifs, et lectures d'accord concurrentes. Une note peut garder son identité motivique tout en passant de fondamentale à extension, ou changer de rôle sous la même classe de basse. La normalisation relative ne rend pas une inversion harmoniquement équivalente.

Chaque appui conserve les rôles ornementaux D02 localisés et les arrivées harmoniques candidates pendant la gate ou jusqu'à une noire après sa fin. La comparaison des cibles relatives ne transforme pas la proximité en destination certaine. Les arrivées contrapuntiques à deux voix sont également liées par appartenance exacte aux événements de préparation ou d'arrivée ; leur classe de résolution ne devient pas une tonalité implicite. Les fonds de moins de trois classes n'obtiennent pas de lecture d'accord inventée. Les périodes sans trame disponible et les groupes non résolus restent distincts d'un fond vide.

Les comparaisons sont disponibles dans les parcours natifs MIDI de familles et de réécritures, dans la partition à référence explicite (réponses et réécritures) et dans les familles autonomes de partition. Les budgets et statuts des recherches parents demeurent visibles ; aucune preuve n'est ajoutée pour un rapport bloqué. Le même comparateur peut évaluer un motif proposé sous plusieurs fonds, sans moteur de composition.

## Exécutions musicales

[Run initial 48230925324](https://github.com/leye0/AnaMu/actions/runs/48230925324), commit 4e1f69940523acfeced77205b09c72d063550bbd : cinq jobs réussis. Quatre MIDI existants (MTE-2316, OLART-233, HR-211, MUCO-242), trois fugues complètes BWV 848/851/855, et le parcours autonome de BWV 851. Le script `analysis/validation/m18_motif_harmony.py` contrôle les empreintes Git des entrées et reconstruit les hauteurs de fond référencées, les classes relatives, les basses, les coordonnées de rôle et le partitionnement rationnel des gates. Aucun écart sur les reconstructions inspectées ; il ne s'agit pas d'une validation indépendante de la théorie de toutes les fonctions harmoniques ni du rappel de tous les appuis.

| Route / source | Paires distinctes par rapport, cumulées | Sous-intervalles de gate comparés |
|---|---:|---:|
| BWV 848, référence et réécritures | 4 947 | 7 489 |
| BWV 851, référence et réécritures | 4 012 | 6 388 |
| BWV 855, référence et réécritures disponibles | 506 | 518 |
| BWV 851, familles autonomes, deux axes | 2 986 | 4 286 |
| Quatre MIDI, familles et réécritures | 190 | 219 |
| Total | 12 641 | 18 900 |

Les paires se recouvrent d'un rapport et axe à l'autre ; les comptes ne sont pas des nombres uniques à l'échelle du corpus.

- MTE-2316 : les 19 paires de familles ont un fond de classes relatives ou de basse différent et des ensembles de rôles différents. Le mi 76 à 0 puis 3840 ticks est tierce de do maj7, puis quinte de la min7 ; les fonds sont [36,60,64,67,71] puis [33,57,60,64,67]. La lecture de la ligne reste distincte de celle de l'accord. La preuve H20 antérieure couvre les quatre fonds do maj7, fa maj7, la m7 et sol7.
- OLART-233 : les familles donnent 23 paires, dont cinq changements de classe/basse relative et 18 changements de registre relatif seuls. La route combinée retrouve sept paires, cinq changements de classe/basse. Un fond d'une classe ne suffit pas à nommer une harmonie.
- HR-211 : les familles donnent 33 paires, 26 fonds relatifs identiques et sept différents ; 11 comparaisons de rôles identiques, deux différentes et 20 sans lecture comparable. Quatorze paires ont des cibles relatives candidates identiques et deux différentes. Les réécritures segmentées fournissent 40 paires, dont 24 à fonds de classe/basse différents. Une seule note chromatique n'autorise pas à qualifier tous les retours de réharmonisations.
- MUCO-242 : 28 paires et 57 sous-intervalles, dont 25 changements relatifs de classes/basse et 21 changements de présence du fond. Les changements internes aux gates sont donc effectivement comparés, contrairement aux seuls témoins à fond stable de la première étude.
- BWV 848 et 851 : les appuis des sujets transformés possèdent de nombreux fonds à deux voix ou moins, sans lecture de triade complète. Les ornements et arrivées restent accessibles indépendamment des lectures de fond. Dans BWV 848, 133 contextes de notes du rapport segmenté écrit portent un candidat ornemental et 86 un candidat d'arrivée harmonique.
- BWV 855 : deux voix, aucune arrivée du noyau de cadence harmonique sur cette partition. Les rapports segmentés bloqués par les budgets des modèles longs restent signalés ; les réponses et réécritures combinées sont exécutées.

## Arrivées contrapuntiques et clôture

[Run 48231058508](https://github.com/leye0/AnaMu/actions/runs/48231058508), commit 52e554ec77e6ec9e0fa89dba0186a073d3678c13 : les cinq jobs réussissent, y compris les familles autonomes après ajout des participants exacts des arrivées contrapuntiques. Les comptes de paires et tranches des trois fugues sont inchangés, aucune divergence de reconstruction. 264 paires (comptées par rapport) possèdent au moins un participant à ces arrivées : BWV 848, 18 ; BWV 851, 220 ; BWV 855, 26. Les familles autonomes ajoutent 179 paires avec participant contrapuntique (82 chromatiques, 97 écrites), soit 443 au total par rapport, sans divergence de reconstruction. BWV 855, tick 5640 : tierce composée (21 demi-tons) vers double octave (24), mouvements -2/+1, classe de résolution si ; l'appui de préparation spine:1:row:65, do dièse 49, est lié sans inventer de cadence harmonique complète. BWV 851, tick 19200 : mouvements +1/-2, tierce composée vers octave, classe ré. Cette géométrie ne certifie pas la fonction de clôture.

M18.a–d clos selon DEFINITION_OF_DONE dans le contrat des appuis contextualisés : comparaison des basses et des fonds sur les gates, réharmonisation et lectures concurrentes, tensions/ornements et destinations candidates, y compris arrivées à deux voix, opération partagée et démonstration native. Les lectures régionales et perceptives globales, les fonctions de phrase et le choix d'une intention harmonique unique restent distincts. Les preuves n'inventent aucun accord sur les fonds incomplets. Aucun corpus ni CI existante modifié, aucune composition générée.
