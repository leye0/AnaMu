# Modalité sans appui grave récurrent — fenêtres sans pédale (chantier 38, H38)

## Matière et opération

HR-214, « Centre modal ré dorien et pédale » : la lecture existante
conditionne les sept rotations à un grave récurrent (ré2, MIDI 38). Le
rapport antérieur laissait ouverte la « modalité sans appui grave ».
CM-211, « Trois sixtes et quartes, trois fonctions » : deux fenêtres
tonales documentées (11520–13440 sur sol, 46080–49920 sur do) n'admettent
que des rotations conditionnelles incomplètes. Ces exemples sont des
études AnaMu existantes, pas des devoirs institutionnels ni des œuvres
transcrites.

- `modal_bass_context.py` gagne `bass_free_modal_window` : une fenêtre
  déclarée uniquement par ses tranches actives/stables (les trames de
  `pitched_segments`), sans condition de basse récurrente, de plus grave
  ni de partition source, et sans reconstruction de pédale. Les douze
  collections diatoniques sont évaluées avec les mêmes attaques uniques
  et durées actives recoupées que `compare_bass_modes`
  (`collection`, `MODE_NAMES`, gamme majeure commune réemployés tels
  quels). Les collections exactes sont retenues sans élection ; à défaut,
  celles minimales en attaques puis ticks extérieurs. Chaque rotation
  retenue porte classes manquantes/extérieures, attaques et ticks
  extérieurs, degrés observés depuis son centre et la liste complète des
  centres équivalents de sa collection.
- Seuils hérités explicites : au moins cinq classes distinctes, sinon
  abstention motivée (`fewer_than_five_distinct_pitch_classes`) avec la
  preuve observée et aucun candidat. Le générateur
  `bass_free_modal_windows` joint des segments adjacents seulement sur un
  silence d'au plus un quart de noire (tolérance héritée des appuis
  graves ; les ticks de gap restent explicites) et n'émet une fenêtre
  qu'à partir de quatre noires de tranches actives cumulées.
- `detectors.py` (`tonal_context`) émet le finding
  `bass_free_modal_compatibility`, concurrent des lectures conditionnées
  par le grave. Ses limites déclarent l'absence de condition de basse et
  `center_and_modal_function=not_established` ; le champ observé
  `bass_condition_required` vaut `false`, `elected_center_pc` et
  `elected_mode_rotation` valent `null`. Aucune pédale n'est reconstruite,
  aucun centre ni mode n'est élu.

## Exécution musicale

Parcours natif borné, sans suite de tests créée ni exécutée :

    python analysis/validation/h38_bass_free_modes.py \
        --jsonl-out /mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/h38/h38.jsonl

    PYTHONPATH=$PWD/analysis python3 -m anamu_analysis --repo . analyse \
        docs/courses/berklee/HR-214/exemple.mid --midi-profile gm1 \
        --out /mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/h38/hr214-cli

Blobs git vérifiés avant lecture, sortie JSON examinée : statut
`complete`, aucun échec, 12 lignes JSON (2 fichiers, 6 cas fenêtres,
2 fenêtres automatiques, 2 findings détecteur, synthèse). La CLI
`analyse` sur HR-214 produit exactement un finding
`bass_free_modal_compatibility` sur 0–15278 avec sept candidats.

| MIDI sous docs/courses/ | Blob vérifié | Attaques / tranches / segments |
|---|---|---:|
| berklee/HR-214/exemple.mid | `ba02e2c01adf996765433944420a868f5a756d28` | 64 / 72 / 8 |
| berklee/CM-211/six-quartes-trois-fonctions.mid | `903eba91fc5867c8d6389a128cdbb040e8fef521` | 108 / 27 / 3 |

### HR-214 relu sans condition de basse — sept rotations, aucun centre élu

Fenêtre entière déclarée 0–15278 (72 tranches, 64 attaques, 7 silences
explicites de 82 ticks entre segments). Classes observées
{0, 2, 4, 5, 7, 9, 11} : la collection de do majeur est la seule retenue,
complète et exacte. Les sept rotations la partagent ; manquantes,
extérieures, attaques et ticks extérieurs sont vides/nuls pour chacune.

| Rotation | Centre (pc) | Degrés observés | Manquantes | Extérieures | Attaques ext. | Ticks ext. | Complète |
|---|---:|---|---|---|---:|---:|---|
| ionian | 0 (do) | 0 2 4 5 7 9 11 | — | — | 0 | 0 | oui |
| dorian | 2 (ré) | 0 2 3 5 7 9 10 | — | — | 0 | 0 | oui |
| phrygian | 4 (mi) | 0 1 3 5 7 8 10 | — | — | 0 | 0 | oui |
| lydian | 5 (fa) | 0 2 4 6 7 9 11 | — | — | 0 | 0 | oui |
| mixolydian | 7 (sol) | 0 2 4 5 7 9 10 | — | — | 0 | 0 | oui |
| aeolian | 9 (la) | 0 2 3 5 7 8 10 | — | — | 0 | 0 | oui |
| locrian | 11 (si) | 0 1 3 5 6 8 10 | — | — | 0 | 0 | oui |

Centres équivalents exposés pour chaque candidat : do ionien, ré dorien,
mi phrygien, fa lydien, sol mixolydien, la éolien, si locrien. Classes
11 (si naturel) : 2 attaques, 3638 ticks actifs — la même évidence qui,
sous condition de grave ré, exclut une compatibilité exacte avec ré
éolien. Ici elle ne sert qu'à la complétude de la collection.

### Lectures concurrentes conservées (examen musical)

- **Conditionnée par le grave (inchangée)** : sur le même span
  0–15278, ré dorien est l'unique rotation complète et exacte *si ré est
  pris comme centre candidat* (grave ré2 récurrent). Cette lecture reste
  debout telle quelle.
- **Sans condition de basse (nouvelle)** : les sept centres équivalents
  de la collection de do restent côte à côte ; ré dorien y figure sans
  être élu, do ionien non plus. La fenêtre ne doit rien au grave : les
  ré graves comptent comme classes observées parmi les autres (classe 2 :
  17 attaques, 25375 ticks), sans pivot, sans pédale reconstruite.
- Aucune des deux lectures ne réfute l'autre : l'appui récurrent peut
  conditionner une audition dorienne, la compatibilité de collection
  demeure plurielle. Le centre perçu n'est établi par aucune des deux
  (`center_and_modal_function=not_established` des deux côtés).

### Contre-fenêtres tonales CM-211 — rotations incomplètes, jamais de centre élu

| Fenêtre | Classes observées | Collections exactes retenues | Rotations | Manquantes | Complète |
|---|---|---|---|---|---|
| 11520–13440 (sur sol) | {0, 2, 4, 7, 11} (5) | do (0), sol (7) | 14 | do : {5, 9} ; sol : {6, 9} | non |
| 46080–49920 (sur do) | {0, 4, 5, 7, 9} (5) | do (0), fa (5) | 14 | do : {2, 11} ; fa : {2, 10} | non |

Extérieures vides, attaques et ticks extérieurs nuls, degrés explicites
par rotation — mais aucune collection complète et deux collections
exactes concurrentes par fenêtre : l'incomplétude est la réponse, pas un
centre. Les findings automatiques du détecteur sur CM-211 portent sur
les trois segments entiers (collection complète de do, sept rotations
chacun), périmètre distinct de ces deux sous-fenêtres documentées.

### Abstention sous cinq classes

HR-214, segment 1920–3758 : classes {2, 4, 5, 9} (4). Statut
`abstention`, motif `fewer_than_five_distinct_pitch_classes`, candidats
vides explicites, preuve conservée (attaques, ticks, span), centre élu
`null`. Le silence n'est pas une négation musicale : la fenêtre est
courte et pauvre en classes, elle ne départage rien.

### Finding détecteur

`tonal_context` émet `bass_free_modal_compatibility` (concept
`harmony.modal_bass_center`) : 1 finding sur HR-214 (0–15278, sept
candidats), 3 sur CM-211 (segments entiers, sept candidats chacun).
Limites portées, notamment : « no recurring-bass condition: window
declared only by active/stable frames; no persistent bass, lowest pitch
or pedal is required, assumed or reconstructed » et
« center_and_modal_function=not_established ». L'observé porte
`bass_condition_required=false`, `elected_center_pc=null`,
`center_and_modal_function=not_established`.

## Limites

- Compatibilité de collection seulement : aucune audition modale, aucun
  centre perçu, aucune fonction, cadence, graphie, style ou modalité
  historique n'est établi. Les sept rotations sont les rotations
  diatoniques modernes d'une même collection, pas des modes historiques.
- La fenêtre automatique joint des segments sur silence bref explicite ;
  aucun sustain acoustique n'est inventé dans les gaps (82 ticks sur
  HR-214). Les fenêtres plus courtes que quatre noires actives ne
  produisent aucun finding automatique ; la relation directe reste
  appelable sur toute fenêtre déclarée.
- Une collection retenue par minimisation des attaques/ticks extérieurs
  (fenêtre sans collection exacte) est une compatibilité dégradée,
  publiée avec ses classes extérieures — jamais une élection.
- Réutilisation en composition : les mêmes collections, degrés,
  attaques et durées actives peuvent évaluer une réalisation proposée
  « sans basse d'appui » — degrés caractéristiques présents/absents,
  classes étrangères pondérées en attaques et en ticks — sans jamais
  désigner un centre à sa place.

## Suite

Restent ouvertes, hors de cette tâche : la confrontation avec la
mélodie et les fins de phrase, les autres modes au-delà des rotations
diatoniques, et l'élection éventuelle d'un centre par une preuve
d'écoute — qui n'appartient pas à cette observation MIDI. Aucune
génération de morceau.
