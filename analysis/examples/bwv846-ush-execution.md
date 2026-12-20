# H32 — Découpage U.S.H. candidat appliqué au prélude BWV 846 (Beaudet)

## Matière et contrat

Le site de Luce Beaudet [L'œil qui entend, l'oreille qui voit](https://bw.musique.umontreal.ca/nm/) cite le
prélude BWV 846 comme exemple de découpage en U.S.H. (unités structurelles harmoniques) ; ce prélude n'avait jamais
été passé dans le noyau de segmentation candidate construit au chantier précédent
(`analysis/examples/ush-segmentation-execution.md`, commit `88f185ae` : module `ush_segmentation`, chaînes
maximales compatibles bornées, zones non couvertes et ruptures au-delà de l'horizon explicites). La présente
tâche applique `functional_units` puis `ush_candidate_partitions` à cet exemple, via l'encodage kern épinglé déjà
utilisé par les validations H26. Aucun nouveau lecteur kern général, aucune redistribution du corpus, aucune
modification du noyau.

Source épinglée : `wtc1p01.krn` (humdrum-tools/bach-wtc, `master`), blob Git
`2ce4e85ed4ed262d82d9ab84ee02b8c8201654ae` (7 188 octets), revérifié par empreinte sha1 de blob avant lecture
dans `analysis/validation/h32_bwv846_ush.py`. Lecture native `read_kern` (PPQ 480) : fin au tick 67 200, 36
barlines (35 numériques + `==|!` final, une mesure de 1 920 ticks), lecture
`sic; ossia excluded; ornaments not expanded; chords not separated`. Topologie : double division initiale au tick 0
(`spine_split` source_row 21, enfants `spine:1`/`spine:3`, puis source_row 22, enfants `spine:1`/`spine:2` ;
première donnée row 23), trois spines dès le départ (`line_start_ticks` tous à 0),
`spine:1` : 413 événements, `spine:2` : 67, `spine:3` : 67. Comptes écrits observés, identiques à ceux consignés
par `h26_double_split_native.py` : 549 attaques écrites (`written_events` pitched avec `attack`), 615 événements
écrits pitched, 132 repos, 545 dates d'attaque distinctes, 546 notes de spines à liaisons fusionnées, 1 barrière
d'accord (`spine:1:row:601:chord` au tick 65 280, 3 touches). 549 notes sonnantes (546 notes + 3 touches membres
de la barrière) sur 545 frames écrites (544 de 120 ticks + la finale de 1 920 ticks).

## Adaptateur local (patron H26 réutilisé, pas de nouveau lecteur)

Les validations H26 construisent leurs entrées depuis les événements écrits du lecteur natif (spines à liaisons
fusionnées, barrières d'accord non séparées) et réutilisent `harmonic_anchors` (format d'ancre : `tick`,
`attack_group_index`, `keys` coattaquées, `root_pc`, `note_ids`, `held_note_ids`, `active_keys`), `written_frames`
et le pont d'arrivée `bridge_arrival_anchors` du détecteur `jazz_voicing_context`. Le présent script réutilise ce
patron tel quel, en deux lectures d'ancrage explicites et jamais confondues :

- **`coattack_strict`** — patron littéral : `keys` = touches attaquées à la date, `root_pc` = plus petite touche
  attaquée, groupes = toutes les dates d'attaque distinctes. Contrôle croisé dans le script : les ticks et les
  `keys` produites coïncident exactement avec `harmonic_anchors` appliqué à des features synthétiques (canal 0,
  identifiants `spine:ligne` conservés) issues des mêmes notes sonnantes.
- **`active_sonority`** — `keys` = sonorité active à la date d'attaque (ensembles identiques à `active_keys`) :
  c'est la lecture sous laquelle le noyau compare `keys` et `active_keys` sans écart.

Dans les deux lectures, le pont d'arrivée H26 est appliqué comme dans le détecteur (ancres dyadiques à 2 classes +
frames écrites) : sur ce prélude, `cadential_arrivals` ne produit aucune arrivée et le pont ne promeut donc aucun
ancre supplémentaire (0 promu, 0 relation, dans les deux lectures). Les unités et partitions candidates sont
ensuite calculées par les noyaux natifs inchangés, et rapportées par plage de ticks et de mesures (mesures lues
comparativement depuis les barlines numériques, 1 920 ticks/mesure), avec zones non couvertes et chevauchements
explicites. Tous les champs `phrase_boundary`, `global_segmentation`, `modulation`, `closure` restent
`not_established`, vérifiés dans le script avant émission.

## Résultats observés (exécution locale relue, JSON du script)

| Lecture | Ancres | Attaques / dates | Unités | Partitions |
|---|---:|---:|---:|---:|
| `coattack_strict` | 1 | 549 / 545 | 0 | 0 |
| `active_sonority` | 235 | 549 / 545 | 0 | 0 |
| Pont H26 (les deux lectures) | 0 promu | — | 0 relation | — |

### Coattaque stricte : 1 ancre, 0 unité, 0 partition

L'arpège à doubles croches attaque une seule touche à la fois sur 544 des 545 dates ; une seule date possède au
moins trois classes de hauteur coattaquées : la barrière d'accord finale au tick 65 280 (mesure 35), `keys`
[36, 48, 64, 67, 72], racine 0. Le patron strict retient donc exactement cette ancre. Aucune paire d'ancres ne peut
former d'unité : `functional_units` rend 0 unité, `ush_candidate_partitions` 0 partition, énumération `complete`.
La zone non couverte de niveau rapport couvre l'unique ancre (indices [0], tick 65 280, mesure 35, dans
l'horizon). Cette absence est bornée au patron de coattaque stricte appliqué à un arpège : elle ne dit rien d'une
segmentation de l'œuvre et n'est jamais comblée par une sonorité inventée.

### Sonorité active : 235 ancres, 0 unité, 0 partition

En lisant la sonorité active à chaque date d'attaque, 235 dates portent au moins trois classes de hauteur actives
(première ancre au tick 240, mesure 1, [60, 64, 67] ; dernière au tick 65 280, mesure 35). Elles se répartissent
sur toutes les mesures sauf 21, 32 et 33, où la sonorité active reste à deux classes de hauteur (mesure 21 :
classes {5, 9} puis {0, 5} / {4, 5} sur basse fa ; mesures 32–33 : basse do avec une seule classe supérieure à la
fois) — lacune d'ancrage, pas une frontière. Malgré ces ancres, le noyau fonctionnel ne produit aucune unité
candidate : il exige, sur des ancres consécutives liées (écart <= 4 noires = 1 920 ticks), une dominante en
position fondamentale (`dominants` : racine de l'ancre = racine dominante, collection complète) suivie d'une
tonique en position fondamentale. Sur les sonorités actives de cet arpège, les collections dominantes apparaissent
en inversion (basse ≠ racine) ou sont suivies, à l'ancre suivante, d'une sonorité sans tonique fondamentale pour
la cible attendue ; aucune paire consécutive ne satisfait la condition, et le pont d'arrivée ne promeut rien
(aucune arrivée cadentielle sur les frames écrites). Résultat : 0 unité, 0 partition, zones de chevauchement 0 —
les deux listes vides sont celles du noyau natif, l'énumération étant `complete`. La zone non couverte de niveau
rapport couvre les 235 ancres (indices 0–234, ticks 240–65 280, mesures 1–35 ; au-delà de l'horizon au sens du
noyau, car les écarts entre ancres successives dépassent par endroits les 1 920 ticks de l'horizon de liaison).

### Lecture comparative par mesures (comparative, pas vérité terrain)

À titre de lecture comparative seulement (jamais comme frontières établies), les 235 ancres actives se lisent
ainsi, par mesure : mesures 1 et 4, 11, 19, 25, 29 portent 4 ancres (sonorité stable basse do / arpège simple) ;
la plupart des autres mesures en portent 8 ; les mesures 23 et 28 en portent 12 ; la mesure 34 en porte 10 ;
mesures 21, 32, 33 : 0 ancre à >=3 classes. Cette répartition décrit la densité d'ancrage de l'adaptateur sur
l'arpège, pas un découpage de l'œuvre : aucune mesure n'est promue en frontière, phrase ou modulation.

## Limites de l'adaptateur (écrites dans le rapport JSON du script)

- **Double division initiale** : les trois spines naissent au tick 0 (rows 21/22, première donnée row 23) ;
  l'adaptateur ne redistribue ni ne fusionne les spines, il lit dates et sonorités actives littérales.
- **Ornements non développés** : lecture `ornaments not expanded; chords not separated` du lecteur natif ; aucun
  ornement n'est expandé ni retiré de la sonorité active ; la barrière finale reste un événement groupé dont les
  touches membres sont seulement énumérées pour la sonorité.
- **Coattaque stricte quasi vide** sur un arpège à une touche par date : 1 ancre sur 545 dates ; l'absence
  d'unités y est une absence bornée à ce patron.
- **Exigence du noyau** (dominante fondamentale -> tonique fondamentale sur ancres consécutives liées) non
  remplie sur les sonorités actives de cette œuvre : 0 unité observée, échec non compensé. Un adaptateur qui
  réduirait l'arpège mesure par mesure ou en agrégeant des fenêtres serait un autre mécanisme, hors du périmètre
  de cette tâche.
- La mesure est une coordonnée comparative (barlines du kern), pas une vérité terrain ; aucune phrase,
  modulation, segmentation définitive ni clôture n'est affirmée pour l'œuvre entière.

## Exécution

Script `analysis/validation/h32_bwv846_ush.py`, workflow dédié
`.github/workflows/h32-bwv846-execution.yml` (lecture seule, checkout sans credentials persistés, timeout borné,
artefact JSON `h32-bwv846-execution`). Exécution locale sur le blob épinglé revérifié : code de sortie 0, statut
`complete`, faits observés consignés ci-dessus relus dans le JSON produit. Le workflow est prêt pour le
déclenchement par l'orchestrateur (aucun push depuis cette tâche). Aucune suite de tests unitaires ; la preuve est
l'exécution musicale relue ci-dessus, dans le périmètre des deux lectures d'ancrage déclarées. La suite H32
antérieure (`h32_segmentation_execution.py` sur HR-112/CM-211) n'est pas rejouée ici : les noyaux
`functional_units`/`ush_segmentation` sont inchangés par cette tâche.
