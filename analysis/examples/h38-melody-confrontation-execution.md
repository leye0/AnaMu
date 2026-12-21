# H38 — Confrontation mélodique par ligne des candidats modaux sur appui grave

## Matière et opération

Le rapport historique du 2 décembre 2026 ([Géométries et modalité](harmonic-geometry-modal-execution.md))
établissait, sur HR-214, que « deux attaques de si naturel et 3638 ticks
actifs de cette classe excluent une compatibilité exacte avec ré éolien » —
au niveau de la collection globale observée sur le span d'appui grave.
La présente tâche rattache cette évidence à chaque ligne source du span,
sans verdict mélodique de mode ni élection de centre.

- `modal_bass_context.py` : `compare_bass_modes` accumule désormais, sur
  exactement les mêmes trames de sonorités supérieures et avec les mêmes
  ticks recoupés que les comptes globaux, les notes comptées par ligne
  source (partition piste/canal). Le nouvel objet
  `melody_confrontation_by_source_line` publie, par ligne : statut
  (`observed`/`abstention`), comptes d'attaques et de ticks par
  intervalle-degré relatif à la classe du grave prise comme centre
  conditionnel, notes détaillées, première/dernière hauteur, et pour
  chacune des sept rotations candidates les notes extérieures à sa
  collection dans cette ligne (classes, degrés, attaques, ticks, ids).
  Les faits caractéristiques sont aplatis en
  `characteristic_degree_facts` (ligne × rotation × degré extérieur).
  Une ligne de l'univers du fichier sans note comptée sur les trames du
  span est une abstention explicite (`no_counted_note_over_bass_support_frames_in_span`,
  hauteurs `null`, comptes vides). La confrontation est aussi portée,
  inchangée, par `confront_bass_cadence`.
- `detectors.py` : le finding `modal_bass_context` de `tonal_context`
  porte cette confrontation dans son observé ; ses limites déclarent
  les faits par ligne et qu'« aucune ligne n'élit le centre modal ».
  Aucune ligne ne fixe à elle seule le centre dans les sorties :
  `elected_center_pc`/`elected_mode_rotation` sont `null`,
  `center_established_by_any_line` et
  `center_established_by_this_line` sont `false`,
  `melodic_mode_verdict` et `center_and_modal_function` restent
  `not_established` au span, par ligne et par confrontation candidat.

Script dédié : `analysis/validation/h38_melody_confrontation.py`
(parcours natif borné, blobs Git revérifiés avant lecture, JSON examiné ;
ce n'est pas une suite de tests, aucune suite n'a été créée ni exécutée) :

    python analysis/validation/h38_melody_confrontation.py \
        --jsonl-out /mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/h38/h38-melody.jsonl

Statut `complete`, aucun échec, 5 lignes JSON (4 fichiers + synthèse).
Les comptes par ligne se réconcilient exactement avec les comptes
globaux par classe de hauteur sur chaque fenêtre (`reconciles_with_global_counts=true`).
Les parcours H38 antérieurs (`h38_cadence_confrontation.py`,
`h38_bass_free_modes.py`) ont été ré-exécutés après l'extension :
statut `complete`, aucun échec.

| MIDI sous docs/courses/ | Blob vérifié | Attaques | Fenêtre(s) citée(s) |
|---|---|---:|---|
| berklee/HR-214/exemple.mid | `ba02e2c01adf996765433944420a868f5a756d28` | 64 | [0, 15278] |
| berklee/CM-211/six-quartes-trois-fonctions.mid | `903eba91fc5867c8d6389a128cdbb040e8fef521` | 108 | [11520, 13440], [46080, 49920] |
| udem/MTE-1221/meme-touche-fa-diese-sol-bemol.mid | `17700a57c7d95f4dfb825c63042113fa8970d928` | 64 | [9600, 13440] |
| berklee/CM-312/vingt-quatre-noires-un-rendez-vous.mid | `f85710afaf7f01252bb4252522f5eeb1168cc847` | 284 | [0, 2088] (témoin d'abstention) |

Degrés ci-dessous : intervalles en demi-tons depuis la classe du grave
(centre conditionnel des candidats), pas des degrés de gamme nommés.

## HR-214 — les deux si naturels attribués à leur ligne

Span **[0, 15278]**, grave ré MIDI 38 (pc 2, partition
`track:0:channel:1`), huit appuis. Rotation exacte et complète
conditionnée au grave : **ré dorien** (inchangée). Trois lignes
chevauchent le span, toutes `observed` :

| Ligne | Attaques | Première → dernière hauteur (MIDI) | Attaques par degré | Ticks recoupés par degré |
|---|---:|---|---|---|
| `track:0:channel:0` | 24 | 62 → 72 | 0:5, 2:4, 3:1, 5:4, 7:4, **9:2**, 10:4 | 0:9095, 2:7276, 3:1819, 5:7276, 7:7276, **9:3638**, 10:7276 |
| `track:0:channel:1` (grave) | 8 | 38 → 38 | 0:8 | 0:14704 |
| `track:0:channel:2` | 32 | 74 → 81 | 0:4, 2:12, 3:8, 7:8 | 0:1576, 2:4728, 3:3152, 7:3152 |

Confrontation à la rotation **ré éolien** (même centre conditionnel ré),
par ligne — c'est ici que l'exclusion devient mélodique et non plus
seulement globale :

| Ligne | Classes extérieures | Degrés extérieurs | Attaques ext. | Ticks ext. | Notes extérieures |
|---|---|---|---:|---:|---|
| `track:0:channel:0` | [11] | [9] | **2** | **3638** | `track:0:event:37` (MIDI 71, attaque 3840, 1819 ticks recoupés), `track:0:event:85` (MIDI 71, attaque 9600, 1819 ticks recoupés) |
| `track:0:channel:1` (grave) | — | — | 0 | 0 | — |
| `track:0:channel:2` | — | — | 0 | 0 | — |

Le si naturel est le degré 9 contre ré (sixte majeure ; l'éolien sur ré
attend le degré 8) : fait caractéristique publié tel quel
(`characteristic_degree_facts` : ligne `track:0:channel:0`, rotation
`aeolian`, degré 9, pc 11, 2 attaques, 3638 ticks, MIDI [71, 71]).
La compatibilité exacte avec ré éolien échoue donc déjà **dans cette
seule ligne** — les deux autres lignes n'ont ni si ni note extérieure à
l'éolien — alors que le rapport historique ne pouvait l'affirmer qu'au
niveau de la collection poolée. Le total par ligne (2 attaques,
3638 ticks, somme des deux notes 1819 + 1819) est identique au total
global historique ; seule l'attribution est nouvelle. Contre le ré
dorien, la même ligne n'a aucune note extérieure (0 attaque, 0 tick) :
le degré 9 y est intérieur. Aucune de ces lignes n'élit ré comme
centre : les champs d'élection sont `null`/`false` sur les trois
lignes, sur leurs sept confrontations et au niveau du span.

## Contre-fenêtres CM-211 — faits par ligne, aucun centre élu

**[11520, 13440] sur sol (pc 7)** — exactes ionien et mixolydien
conditionnelles, aucune complète (inchangé). Quatre lignes `observed`,
2 attaques chacune : la ligne de grave `track:1:channel:0`
(43 → 43, degré 0 : 2 attaques / 1920 ticks) et `track:2:channel:1`
(55 → 55, degré 0 seul) ne portent que le degré conditionnel ;
`track:3:channel:2` (60 → 59, degrés 4 et 5) porte le si (degré 4,
MIDI 59) extérieur aux rotations dorien, phrygien, éolien et locrien
sur sol — 1 attaque / 960 ticks dans cette ligne seule ;
`track:4:channel:3` (64 → 62, degrés 7 et 9) porte le mi (degré 9)
extérieur au phrygien et à l'éolien sur sol (1 / 960). Les appuis
cadentiels documentés de cette fenêtre ne deviennent pas un centre
modal par la mélodie : `center_and_modal_function=not_established`.

**[46080, 49920] sur do (pc 0)** — exactes ionien et mixolydien, aucune
complète. Quatre lignes `observed` (3 attaques chacune) :
`track:1:channel:0` grave (48, degré 0 seul) ;
`track:2:channel:1` (55 → 55, degrés 7:2, 9:1) porte le la (degré 9)
extérieur au phrygien et à l'éolien sur do (1 / 960) ;
`track:3:channel:2` (60 → 60, degré 0 seul) ;
`track:4:channel:3` (64 → 64, degrés 4:2, 5:1) porte le mi (degré 4)
extérieur au dorien, éolien, phrygien et locrien sur do (2 / 2880).
Là encore, chaque exclusion est localisée à sa ligne ; aucune ligne
ne fixe do (ni fa) comme centre.

## MTE-1221 [9600, 13440] sur sol — aucune rotation exacte, par ligne

Quatre lignes `observed`, 2 attaques chacune. Le mi♭ (pc 3, degré 8
contre sol) est porté par `track:3:channel:2` (63 → 62, degrés 7 et 8) :
extérieur à l'ionien et au mixolydien sur sol, 1 attaque / 1920 ticks
dans cette ligne. Le si (degré 4) est porté par `track:2:channel:1`
(60 → 59, degrés 4 et 5) : extérieur au dorien, phrygien, éolien et
locrien sur sol, 1 / 1920. Le grave `track:1:channel:0` (43, degré 0
seul) et `track:4:channel:3` (67, degré 0 seul) n'ont aucune note
extérieure à aucune rotation — ce qui ne les promeut pas : aucune
rotation n'est exacte sur le span, et aucun centre n'est élu.

## Abstention explicite — CM-312 [0, 2088]

Témoin réel, distinct des fenêtres précédentes où toutes les lignes
sont observées. Span **[0, 2088]**, grave ré (pc 2, MIDI 50,
`track:5:channel:4`), exactes dorien et éolien conditionnelles,
aucune complète. Sur les cinq lignes de l'univers du fichier :

| Ligne | Statut | Attaques | Première → dernière hauteur | Comptes par degré |
|---|---|---:|---|---|
| `track:1:channel:0` | observed | 9 | 74 → 77 | 0:3, 2:3, 3:2, 10:1 |
| `track:2:channel:1` | observed | 2 | 62 → 65 | 0:1, 3:1 |
| `track:3:channel:2` | **abstention** | 0 | null → null | {} |
| `track:4:channel:3` | **abstention** | 0 | null → null | {} |
| `track:5:channel:4` (grave) | observed | 3 | 50 → 62 | 0:2, 7:1 |

Les deux abstentions portent le motif
`no_counted_note_over_bass_support_frames_in_span`, des comptes vides
et aucune confrontation candidat : l'absence d'une ligne est publiée
comme absence de preuve mélodique sur ce span, pas comme un silence
interprété. Les lignes observées exposent leurs notes extérieures par
rotation (ex. `track:1:channel:0` : fa, degré 3 contre ré, extérieur au
mixolydien sur ré, 2 attaques / 259 ticks dans cette ligne).

## Finding détecteur

`tonal_context` émet le finding `modal_bass_context` avec la
confrontation dans l'observé : 1 finding sur HR-214 (3 lignes, 0
abstention), 2 sur CM-211, 1 sur MTE-1221, 12 sur CM-312 (dont 2
abstentions par span sur les premiers spans). Ses limites déclarent
notamment la confrontation par ligne sur les mêmes trames comptées,
les degrés caractéristiques comme faits par ligne, et qu'« aucune
ligne n'élit le centre modal » ; le finding conjoint
`modal_bass_cadential_confrontation` porte la même confrontation dans
son observé, inchangée. `center_and_modal_function` reste
`not_established` partout.

## Limites

- Degrés relatifs à la classe du grave prise comme centre
  conditionnel des candidats uniquement. Une note extérieure à une
  rotation dans une ligne est un fait de collection localisé ; ce
  n'est ni un verdict mélodique de mode (`melodic_mode_verdict`
  reste `not_established`), ni une élection du centre par la ligne
  la plus riche, la plus grave ou la seule porteuse d'un degré
  caractéristique.
- Lignes = partitions piste/canal (source lines), pas des voix
  musicales inférées ; l'identité de voix, le centre perçu, la
  fonction, la graphie et la clôture restent `not_established`.
- Comptes sur les trames d'appui comptées par la comparaison
  existante (ticks recoupés, silences de 82 ticks sur HR-214
  explicites, aucun sustain inventé) ; une ligne absente de ces
  trames s'abstient, sans négation musicale.
- Preuve bornée aux cinq fenêtres citées des quatre MIDI ; aucune
  généralisation au répertoire.
