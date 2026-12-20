# H33 — Preuve native : substitution, interpolation, déviation et réduction du cycle fonctionnel

## Matière et contrat

Cette tâche ne change aucun noyau. Elle versionne le parcours de preuve du chantier 33 sur le modèle des
parcours H32 : le script `analysis/validation/h33_cycle_interventions_execution.py` vérifie le blob Git de
chaque MIDI témoin, exécute le moteur natif par sa CLI
(`analyse --midi-profile gm1`, en sous-processus), relit le `report.json` produit et n'émet le statut
`complete` que si chaque fait attendu — kinds, portées, statuts d'intention, invariants de degrés observés —
est réellement observé dans ce JSON. Les rapports CLI volumineux sont supprimés après lecture ; la sortie
du script est un JSON compact (une ligne par témoin, une ligne de résumé), conservée comme artefact.

Le workflow dédié `.github/workflows/h33-cycle-interventions-execution.yml` suit le même modèle que les
workflows H32 : permissions `contents: read` uniquement, checkout sans credentials persistés, timeout borné
(20 minutes), artefact JSON. Aucun workflow existant ni la CI documentaire n'est modifié ou contourné.
Le workflow n'a pas été déclenché depuis cette tâche (aucun push n'était autorisé dans son périmètre) :
la commande exacte qu'il exécute a été rejouée localement sur ce commit et a terminé avec le statut
`complete` ; le run GitHub sur le commit livré reste à déclencher par push/`workflow_dispatch` de
l'orchestrateur, sans qu'aucun lien de run soit affirmé ici.

Commandes :

```bash
H33_OUT=/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/opencode/h33/cli-out \
  python analysis/validation/h33_cycle_interventions_execution.py \
  > /mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/opencode/h33/h33-cycle-interventions.json
# Run local observé : code de sortie 0, 6 lignes JSON, résumé h33_cycle_interventions.status == "complete",
# failures == [], abstentions des fichiers témoins comptées à 0.

python -m pip install -e ./analysis   # étape d'installation du workflow dédié
python analysis/validation/h33_cycle_interventions_execution.py > h33-cycle-interventions.json
```

Recensement du stock pour les abstentions : balayage local (même commit `541da205`) du détecteur natif
`jazz_voicing_context` sur les 240 MIDI de `docs/courses/**/*.mid`, niveau détecteur et non rejeu par le
script ni par le workflow ; sortie consignée sous
`/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/opencode/h33/stock-sweep.json`. Ce recensement
ne sert qu'à nommer les types sans témoin dans le stock ; tous les témoins positifs ci-dessous sont relus
par le script sur les fichiers cités.

## Témoins rejoués par le script (lecture seule, blobs revérifiés)

| Témoin | Fichier | Blob Git | Attaques | Unités/plagals/formules lus |
|---|---|---|---:|---|
| CM-212 (cœur) | `docs/courses/berklee/CM-212/tonicisation-ou-region-en-sol.mid` | `6303dfee2f152a3158213ff471cd490a168e9e7e` | 132 | 9 / 0 / 30 |
| OLART-234 (cœur) | `docs/courses/berklee-online/OLART-234/cadencer-sans-conclure.mid` | `87448c2edcdd58508b2e5c509a8155a259decf68` | 108 | 5 / 0 / 13 |
| HR-112 (cœur) | `docs/courses/berklee/HR-112/exemple.mid` | `d4f4ce1055ef66ef67c9257e08d7284de273464b` | 35 | 3 / 0 / 4 |
| HR-212 (cœur) | `docs/courses/berklee/HR-212/dominante-resout-devie-ou-glisse.mid` | `592bfb038863ab39d81b03fa150dd163644c4dd2` | 100 | 5 / 0 / 16 |
| OCOMP-367 (appoint, appliquée interpolée) | `docs/courses/berklee-online/OCOMP-367/exemple.mid` | `5697111c8b7630c99530f61c8b3738b22d123e59` | 100 | 7 / 0 / 18 |
| CM-320 (appoint, plagal VI) | `docs/courses/berklee/CM-320/six-croches-deux-reliefs.mid` | `8db972a6663ed46bf1ba938d5978cb9019606a76` | 704 | 0 / 4 / 0 |
| OLART-234 la-même-ligne (appoint, tête VI) | `docs/courses/berklee-online/OLART-234/la-meme-ligne-devient-la-basse.mid` | `42e1d68190c190207efd08cd021e731f5e4af91e` | 94 | 1 / 0 / 1 |
| MTE-1221 (appoint, déviations) | `docs/courses/udem/MTE-1221/meme-touche-fa-diese-sol-bemol.mid` | `17700a57c7d95f4dfb825c63042113fa8970d928` | 64 | 4 / 0 / — |

Les quatre témoins d'appoint ne remplacent pas le cœur requis : ils portent uniquement les faits absents
des quatre fichiers du cœur (appliquée interpolée, départ plagal VI, tête substituante VI, déviations de
type 2/3), comme le montre le recensement ci-dessous.

## Faits observés, par tâche du plan

### 1. Généralisation de l'interpolation pléonastique au-delà de IV–II avant V — témoin positif

CM-212, unité [14400, 21120] en do majeur : `adjacent_predominant_interpolation_candidate` sur les indices
[9, 10, 11] avec degrés [[4], [2], [5]], et `pleonastic_pair_candidate` sur [9, 10] avec degrés [4, 2].
Les deux ancres portent `interpolation_candidate: true` avec degrés observés inchangés ([4] puis [2], aucun
slot de substitution), et l'arête [9, 10] reste `unresolved` sans alternative : la paire est marquée, jamais
électée ni supprimée. Le recensement du stock compte 5 interventions pléonastiques d'unité dans 3 fichiers
(CM-212 ×3, `OLART-233/meme-depart-autre-tonalite.mid` blob `0362ed409e895a9d494572751a3e23f55e7a57a7`,
`MUTH-251/diminue-ornement-ou-dominante.mid` blob `8f41d6c7c4aed04d3ac0dcbb8084ada742d68752`).

### 2. Marches internes non cycliques comme interpolation de type 2 — abstention

Aucun `interpolated_sequence_candidate` n'est observé : ni dans les huit rapports CLI du script (comptés à
zéro et assertés), ni dans le recensement des 240 MIDI pédagogiques. Aucune pièce n'a été fabriquée pour
combler ce type ; il reste consigné comme abstention du stock, pas comme absence musicale démontrée.

### 3. Typologie Beaudet des déviations et ordre substitution > interpolation > déviation — témoins positifs

- Type 1 (réinterprétation sémantique) : HR-112, unité [0, 7680], arête [0, 1] — l'alternative
  `deviation_type1_semantic_reinterpretation_candidate` subsiste avec `election: not_established` sous la
  préférée `cycle_neighbor`. Seul témoin du stock (1 arête, 1 fichier).
- Type 2 (réinterprétation enharmonique, sixte allemande relue en dominante) : MTE-1221, unité
  [5760, 13440], arêtes [3, 4] et [4, 5]. Seul fichier du stock (2 arêtes).
- Type 3 (glissade chromatique observée) : MTE-1221, arête [5, 6] (avec `chromatic_connection` porté) et
  HR-211 `une-note-change-iv-majeur-mineur.mid` (blob `7405cb89eddbeda05c0d6949ac268de12a81110c`) ; 4 arêtes
  dans 2 fichiers au recensement.
- Type 4 (saut sec vers V) : `jump_to_dominant_candidate` sur 7 arêtes dans 4 fichiers du stock, dont
  l'arête concurrente de la tête substituante ci-dessous.
- Ordre de préférence observé : substitution > interpolation > déviation (1, 2, 3, 4) > saut sec. Sur
  MTE-1221, l'arête [1, 2] de l'unité [0, 5760] porte à la fois `iv_for_ii_substitution_candidate`
  (préférée) et `deviation_type3_chromatic_glide_candidate` : les deux lectures restent exposées.

### 4. Substituts de I en tête d'unité (VI, III) — VI positif, III en abstention

OLART-234 `la-meme-ligne-devient-la-basse.mid`, unité [20160, 23040] en ré mineur : l'arête initiale
[13, 14] porte deux alternatives concurrentes, `tonic_substitute_head_candidate` (préférée, rang
substitution) et `jump_to_dominant_candidate` (type 4 conservé). L'ancre 13 garde son degré observé [6]
avec slot structurel [1] ; les degrés observés de l'unité restent [6], [5], [1]. C'est le seul témoin de
tête substituante du stock (1 arête, 1 fichier, départ VI) : aucun départ III→II n'est observé dans les
240 MIDI balayés.

### 5. Contenus plagaux Beaudet (départs VI/III, préparation napolitaine, intention plagale) — VI positif, III et napolitain en abstention

CM-320 `six-croches-deux-reliefs.mid` : quatre candidats plagaux à départ VI observés aux spans
[7200, 10080], [27360, 30240], [47520, 50400] et [67680, 70560] — `start_degree: 6`,
`preparation_degrees: [4]`, `preparation_families: [diatonic_predominant]`, forme
`start_degree_preparation_tonic`. Chaque ligne porte `neapolitan_preparation: false` et l'abstention
explicite `no_neapolitan_family_in_preparation_shapes_for_anchor_and_target` : la préparation napolitaine
n'est admise que si la famille est réellement émise, jamais inventée. Le recensement du stock compte
28 lignes plagales au total, dont 6 à départ 6 (CM-320 ×4, `ET-123/exemple.mid` blob
`11f8fee255119564512ddccb0f63747a918f52fc` au span [5760, 9600], `PW-111/exemple.mid` blob
`e6bf57a81944b7dc324220dab521ba6803a4dda5` au span [3840, 7680]), 0 à départ 3 et 0 napolitaine.
Intention plagale (spec `h33-plagal-unit.json`, portée exacte [7200, 10080]) :
`require-vi-start-plagal` → `supported` ; `avoid-neapolitan-on-witness` →
`not_observed_not_proven_absent` (l'absence n'est pas prouvée, seul le témoin napolitain est absent).

### 6. Formules à suffixe interpolé — témoin positif

CM-212 : neuf lectures de formule portent des `interpolated_positions` ; le témoin asserté est la lecture
de span [15360, 21120] dont la position interpolée (ancre 10) a pour `basis: interpolation_candidate`,
pour degrés observés [2] inchangés et pour voisinage de gabarit [4, 5]. Le suffixe étendu ne compte pas
comme degré observé et garde sa base distincte. Le recensement compte des positions interpolées de formule
dans 3 fichiers du stock (CM-212, OLART-233 `meme-depart-autre-tonalite`, MUTH-251
`diminue-ornement-ou-dominante`).

### 7. Prédicat d'intention par mécanisme d'intervention — témoins positifs et contre-portées

Specs versionnées rejouées par la CLI (`--harmonic-intent`, route `midi_ticks`/`gm1`) :

- CM-212 (préfixe `cm212` de `h33-intervention-kind.json`) : portée exacte [15360, 21120] →
  `supported` pour `adjacent_predominant_interpolation_candidate` (témoin avec `intervention_kind` et
  `observation_index` relus), `pleonastic_pair_candidate` → `supported`, position interpolée (`interpolation_candidate`)
  → `supported` ; la même exigence décalée d'une ancre [14400, 21120] → `not_demonstrated` ; l'évitement de
  l'interpolation sur la portée exacte → `avoidance_conflict`. Le même parcours en profil `unknown` reste
  entièrement `blocked_input_or_detector`.
- HR-112 (préfixe `hr112`) : `applied_dominant_substitution_candidate` sans autorisation → `substitution_only`,
  avec `allow_structural_substitution: true` → `supported` (span [7680, 11520], formule
  `predominant_dominant_tonic` en do majeur).
- HR-212 (`hr212.json` historique + préfixe `hr212` fusionnés en un seul parcours) : les six statuts
  historiques sont inchangés (`iv-v-i` supported, `strict-ii-v-i` substitution_only, `alternative-slot`
  supported, `avoid-iv-v-i` avoidance_conflict, `deceptive-arrival` supported, `unfulfilled-authentic`
  not_demonstrated) ; le prédicat IV-pour-II seul → `substitution_only`, et l'interpolation seule exigée sur
  le même span → `not_demonstrated`.

## Faits du cœur : IV pour II, appliquée, arrivée détournée

- **IV pour II** : HR-212 (3 unités [0, 5760], [17280, 23040], [34560, 40320] : arête
  `iv_for_ii_substitution_candidate`, degré observé [4] et slot [2] distincts), CM-212 (unité
  [0, 5760]) et OLART-234 `cadencer-sans-conclure` (5 unités mineures, 5 arêtes IV-pour-II, spans
  [1920, 2880], [2880, 5760], [11520, 12480], [14400, 15360], [17760, 19200]). Le recensement compte
  94 arêtes IV-pour-II dans 34 fichiers du stock. Sur HR-212, les deux formules du span [1920, 5760]
  subsistent ensemble : `predominant_dominant_tonic` (position en substitution structurale, observé [4],
  option [2]) et `subdominant_dominant_tonic`.
- **Appliquée substituante** : HR-112, unité [3840, 11520] — `applied_dominant_substitution_candidate`
  aux indices [3, 4], degré remplacé 6, destination 2, dominante locale racine 9 (septième, cible 2) ;
  l'ancre 3 garde un degré observé vide avec slot [6]. Recensement : 15 interventions d'unité dans
  9 fichiers.
- **Appliquée interpolée** : OCOMP-367, unité [9600, 28800] — `applied_dominant_interpolation_candidate`
  aux indices [5, 6, 7] (prédécesseur 1, destination 4), ancre 6 interpolée à degré observé vide ; la même
  unité porte aussi une appliquée substituante aux indices [8, 9] (slot [1] sur l'ancre 8), contraste
  conservé. Seul témoin du stock (1 intervention, 1 fichier) ; aucune appliquée purement locale
  (`applied_dominant_local_candidate`) n'est observée dans les 240 MIDI.
- **Arrivée détournée** : HR-212, unité [23040, 28800] de terminal `deceptive` — arête [12, 13]
  `tonic_substitute_deceptive_candidate` préférée, degré observé [6] à l'ancre 13 avec slot [1]. Second
  témoin du stock : `HR-212/exemple.mid` (blob `2643d211fa70f5d649f84a720feb0a6ae348d5fc`).

## Contre-cas assertés sur chaque rapport

- **Aucune note inventée** : tout `note_id` d'ancre des unités lues appartient aux notes des features du
  même rapport CLI ; les degrés observés ne sont jamais réécrits par les slots (IV observé [4] avec slot
  [2] ; appliquée HR-112 à degré observé vide avec slot [6] ; tête VI observée [6] avec slot [1]) ; les
  arrivées dyadiques d'OLART-234 gardent `chord_size: 2` et `unobserved_fifth_pc: 9` explicite — la quinte
  absente n'est pas fabriquée.
- **Lectures concurrentes préservées** : les trois unités HR-112 qui se chevauchent restent trois unités
  distinctes ; l'arête pléonastique CM-212 reste `unresolved` ; l'arête MTE-1221 garde IV et déviation de
  type 3 ensemble ; l'arête de tête OLART-234 garde la tête substituante et le saut sec ; les deux formules
  HR-212 du même span coexistent. L'ordre de préférence ordonne les alternatives, il n'en élit aucune.
- **Réduction jamais imposée** : `phrase_boundary` et `global_segmentation` valent `not_established` sur
  chaque unité fonctionnelle, `cadence`/`phrase_boundary`/`closure`/`global_segmentation` valent
  `not_established` sur chaque ligne plagale (sans dominante principale), et `catalogue_identity` vaut
  `not_established` sur chaque formule. Aucun slot structurel n'est présenté comme un accord joué.

## Abstentions consignées

| Type | État dans le stock (240 MIDI) | État dans les 8 fichiers du script |
|---|---|---|
| Interpolation de type 2, séquence interne encadrée (`interpolated_sequence_candidate`) | 0 témoin | 0 (compté et asserté) |
| Départ plagal III (`start_degree: 3`) | 0 témoin sur 28 lignes plagales | 0 |
| Préparation napolitaine (`neapolitan_preparation: true`) | 0 témoin ; abstention explicite par ligne VI | 0, abstention portée par chaque ligne CM-320 |
| Tête substituante III→II | 0 témoin (1 seule tête au total, VI) | 0 |
| Appliquée locale pure (`applied_dominant_local_candidate`) | 0 témoin | 0 |
| Déviation type 1 / type 2 | 1 fichier chacun (HR-112 / MTE-1221), rejoués | présents via les témoins d'appoint |

Ces abstentions décrivent le stock pédagogique effectivement balayé ; elles ne prouvent pas l'absence
musicale des phénomènes hors de ce stock.

## Limites consignées

- Le périmètre prouvé est celui des ancres coattaquées `gm1` du noyau courant (au plus douze arêtes,
  horizon de quatre noires par écart, budgets d'ancres existants inchangés par cette tâche) : aucune
  généralisation à tout le répertoire, aucune typologie complète de Beaudet au-delà des kinds émis et
  observés ci-dessus.
- Les intentions sont exactes en portée et en coordonnées (`midi_ticks`, profil `gm1`) : une portée
  décalée d'une ancre n'est pas démontrée, une substitution seule ne vaut pas réalisation, et le profil
  `unknown` reste bloqué.
- Le recensement des 240 MIDI est une exploration locale au niveau du détecteur, consignée pour les
  abstentions ; il n'est pas rejoué par le script ni par le workflow et ne relève aucun palier.
- Le run GitHub Actions du workflow dédié n'a pas été observé dans cette tâche (push interdit au périmètre
  de la tâche) : seul le fichier de workflow et l'exécution locale de sa commande exacte sont vérifiés ;
  le lien, l'état et l'artefact du run devront être consignés après déclenchement sur le commit livré.
- Aucune suite de tests unitaires ; la preuve est l'exécution musicale relue ci-dessus (JSON du script,
  blobs revérifiés, commandes citées), dans le périmètre des huit MIDI témoins et du recensement déclaré.
