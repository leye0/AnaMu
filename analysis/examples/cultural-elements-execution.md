# Pont culturel : `lecture.json` (4 Mio) → éléments culturels avant LLM

Exécution locale du 23 décembre 2026, branche `agent/cli-l1-backbeat`.
jour. Transformateur : `analysis/anamu_analysis/cultural_elements.py`
(`anamu.cultural-elements/1`). Aucun LLM appelé, aucun détecteur nouveau,
aucune suite de test créée ou exécutée.

## Principe

Le `lecture.json` du moteur est un artefact de preuve : enveloppe compacte
(`anamu.compact-report/2`) avec tables internées, pointeurs `{"$obj": …}` /
`{"$list": …}` (2182 + 3969 occurrences sur a19), identifiants de notes,
hashes d’implémentation. Il est exact mais illisible pour un LLM aval :
le pattern d’accords de la famille principale y vaut littéralement
`{"$list": "lst:4e41…"}`.

Le transformateur décompacte (`compact_report.expand_value`, inverse
exact du codec), puis ne conserve que les faits déjà établis, **nommés
dans le vocabulaire des cours** : chaque bloc est rattaché aux concepts
de `analysis/knowledge/concepts.json` (239 concepts, sources
path+heading de cours copiées dans la sortie). Les alternatives
concurrentes, les limites et les statuts honnêtes sont portés tels
quels ; rien n’est tranché par le transformateur.

## Correspondance blocs → concepts → cours (extraits)

| Bloc culturel | Concepts source | Exemple de source de cours |
|---|---|---|
| identification | `rhythm.notated_grid`, `notation.key_events` | CM-320 (mètre impair), OMPRD-386 (quantification ≠ microtiming) |
| structure | `form.independent_returns`, `orchestration.layer_inventory_transition`, `orchestration.active_texture_density` | OCOMP-367 (forme mosaïque), AR-331 (section réduite → tutti), CM-441 (couches orchestrales) |
| harmonie | `harmony.sonority`, `harmony.lowest_pitch`, `harmony.modal_bass_center`, `form.harmonic_reduction_metric` | OCOMP-367 (« une suite de sonorités n’implique pas une progression »), MUTH-528 (surface/niveaux), HR-214 (centre modal) |
| rythme/groove | `rhythm.subdivision_alternatives`, `rhythm.interlayer_timing`, `percussion.attack_layout`, `style.backbeat_rock` | OPERC-160 (rapports de croches), OMPRD-386 (groove, P-6), CM-343 (clavier GM ≠ hauteurs) |
| mélodie | `motif.autonomous_families`, `pitch.support_attacks` | MUCO-242 (économie des moyens), OCOMP-367 (collection → mélodie) |
| orchestration GM | `notation.key_events`, `sound.velocity`, `sound.sustain` | CM-343 (écriture MIDI ≠ notation), OPERC-160 (ghost notes) |

Chaque entrée `vocabulaire_cours` de la sortie porte : `concept_id`,
`nom_fr`, `question`, `definition`, `sources_cours` (path + heading),
`limites` — le LLM aval peut citer le cours sans l’avoir lu.

## Résultats mesurés

| Pièce | `lecture.json` | Éléments culturels | `$obj`/`$list` | Citations cours |
|---|---|---|---|---|
| a19 | 4.3 Mio | 108 746 octets (indenté) | 0 / 0 | 85 |

Facteurs de réduction ≈ 40×, sans perte des alternatives : exemple a19,
cycle principal résolu en clair — pattern `Sol majeur – Ré majeur –
La majeur – Fa♯/Sol♭ mineur`, centres conditionnels conservés
(`IV–I–V–iii` en Ré majeur **ou** `bVI–bIII–bVII–v` en Si mineur
naturel, base `conditional_diatonic_compatibility_not_established_key`),
blocs datés en mm:ss **et** en ticks. L’inventaire GM porte les noms
GM1 des programmes déclarés (table complète des programmes vus :
16 Drawbar Organ, 51 SynthString 2, 62 Synth Brass 1, 79 Ocarina
ajoutés après mesure) ; les surfaces de percussions portent leurs noms
GM1 nominaux depuis `anamu.midi_programs.GM_PERCUSSION_KEYS`.

## Trous culturels nommés (rendus, pas remplis)

Deux concepts des blocs n’ont **aucun détecteur** et restent
`documented_not_implemented` dans la sortie (`trous_culturels`) :

- `orchestration.register` (registre encodé / tessiture jouable,
  requires midi+score+context) — les registres observés sont publiés,
  la jouabilité instrumentale reste une limite.
- `vocal.text_alignment` (requires midi+lyrics+score+context) —
  `evenements_paroles_lus: 0` est publié comme fait du fichier.

À l’échelle des 239 concepts : 17 sans détecteur au total, 189 hors
transformateur ne les invente pas ; il les liste pour que le LLM aval
les rende comme limites.

## Limites

- Le transformateur projette ce que le scope lecture a calculé ; il ne
  crée ni section nommée (couplet/refrain restent des
  `candidate_roles` avec `role_status` concurrent), ni tonalité
  tranchée, ni identité de voix chantée (`declared_source_partition_not_a_voice`).
- Les programmes GM sont des **déclarations du fichier**, jamais des
  instruments prouvés : la sortie le nomme (`programmes_gm_declarees`).
- Reste à brancher bout en bout : un générateur LLM consommant ce JSON
  culturel avec prompt aveugle (aucun titre/artiste), gabarit 10
  rubriques type Gemini (§3.1) et confrontation affirmation par
  affirmation aux 50 aveugles existantes.

## Rejouer

```bash
mkdir -p analysis/.cache/cultural/tmp analysis/.cache/cultural/lock
TMPDIR=$PWD/analysis/.cache/cultural/tmp .venv/bin/python -m anamu_analysis \
  analyse-piece corpus/pop/llm-analysis-blind50/a19.mid --midi-profile gm1 \
  --format lecture --heavy-lock-dir $PWD/analysis/.cache/cultural/lock \
  --out analysis/.cache/cultural/out/a19
.venv/bin/python -c "
import sys, json; sys.path.insert(0, 'analysis')
from pathlib import Path
from anamu_analysis.cultural_elements import transform_file
print(json.dumps(transform_file(Path('analysis/.cache/cultural/out/a19/lecture.json')),
                 ensure_ascii=False, indent=1))" > a19-culturel.json
```
