# R50 — Benchmark figé avant promotion totale

Rejeu borné par `analysis/validation/r50_benchmark_before.py` (sous-processus séquentiels timeoutés, un seul run lourd à la fois — la sonate 96 —, aucun réseau, aucun LLM : Intent structuré → `build_composition_plan` sans `vocabulary=` explicite — défaut produit de `compose()` — → génération bornée → critique → MIDI relu ; registres rejoués en comptages purs ; gardes r49 rejouées ; sondes percussions pures). **Aucun code produit modifié** : ce benchmark fige les références chiffrées du besoin r_057be5b0 avant l'extension du chantier 50 (promotion totale).

- Commande unique de reproduction : `timeout 300 python3 analysis/validation/r50_benchmark_before.py` (commit de départ `d0f30fab981f6cddd46beea909f60831b1ae461a`, seed 42).
- Budgets confrontés (publiés r44/r46, `anamu.composition-time-budgets/2`) : symbolique ≤2,0 s (≤16 créneaux) / ≤5,0 s (17-32) / ≤5,0 s (33-64) / ≤16,0 s (65-120) ; plan ≤10,0 s ; critique ≤30,0 s. Intent structuré, exports MIDI, rejeu des registres, gardes et sondes : aucun budget publié séparé — mesurés, non imputés.
- Références r49 comparables : sonate 33/96, trio 12/36, benchmark 11/32 (corps entier), pièce moderne 15/40 (campagne r49).

## Registres rejoués (comptages purs, lecture seule)

- Couverture : 424 documents / 419 identités ; 78 attestés / 346 lacunes par motif `{'lacune_documentaire_sans_apprentissage_atteste': 19, 'lacune_non_reconciliee': 309, 'lacune_sans_concept_mobilisable_etabli': 18}` (rejeu 0.014 s).
- Concepts : 236 `{'declare_seul': 29, 'prouve': 180, 'sans_preuve': 27}` ; modernes 62 `{'declare_seul': 19, 'prouve': 22, 'sans_preuve': 21}`, 40 en décision (d).
- Vocabulaire : 68 concepts hors unités prouvées (catalogue 36 + non-promues 32) ; 185 utilisés dans au moins une unité. Contrôles vs déclarés : `{'couverture_documents': True, 'preuves_total_236': True, 'vocabulaire_hors_unites_68': True, 'vocabulaire_utilises_185': True}`.

## Benchmark r48/r49 — sonate violon-piano, 32 créneaux

- Vocabulaire par défaut : `sources.vocabulary.status`=`loaded` ; plan `proposed` (executable=True), réalisation `proposed`, critique `ok` (blocking=[]).
- Génériques : **11 / 32** (part 0.3438) — référence r49 11/32, identique=True. Positions globales : `[0, 3, 6, 9, 11, 14, 17, 20, 22, 25, 28]`.
- Unités pilotantes (accords d'origine `vocabulary`) : `['cadence_schema_arrivee', 'schema_predominant_dominante']` ; citées : `['cadence_schema_arrivee', 'schema_predominant_dominante']`.
- Temps : intent 0.0 s (budget publié : aucun), plan 0.098 s (≤10.0 s), symbolique 1.057 s (≤5.0 s pour 32 créneaux), critique 0.108 s (≤30.0 s), exports+relecture MIDI 0.022 s (budget publié : aucun) ; wall sous-processus 1.616 s (timeout 60.0 s). Within budgets publiés = True.
- MIDI relu : 3131 o, program_change=True, note_on 402, événements 402.

| Section | Créneaux | Génériques | Part | Positions génériques (dans la section) | Origines vocabulaire/générique | Pilotantes |
|---|---:|---:|---:|---|---:|---|
| `S1` | 11 | 4 | 0.3636 | `[0, 3, 6, 9]` | 7/4 | `['cadence_schema_arrivee', 'schema_predominant_dominante']` |
| `S2` | 11 | 4 | 0.3636 | `[0, 3, 6, 9]` | 7/4 | `['cadence_schema_arrivee', 'schema_predominant_dominante']` |
| `S3` | 10 | 3 | 0.3 | `[0, 3, 6]` | 7/3 | `['cadence_schema_arrivee', 'schema_predominant_dominante']` |

## Trio r46/r49 — violon/violoncelle/piano, 36 créneaux

- Vocabulaire par défaut : `sources.vocabulary.status`=`loaded` ; plan `proposed` (executable=True), réalisation `proposed`, critique `ok` (blocking=[]).
- Génériques : **12 / 36** (part 0.3333) — référence r49 12/36, identique=True. Positions globales : `[0, 3, 6, 9, 12, 15, 18, 21, 22, 24, 27, 30]`.
- Unités pilotantes (accords d'origine `vocabulary`) : `['cadence_schema_arrivee', 'schema_predominant_dominante']` ; citées : `['cadence_schema_arrivee', 'schema_predominant_dominante']`.
- Temps : intent 0.0 s (budget publié : aucun), plan 0.043 s (≤10.0 s), symbolique 1.273 s (≤5.0 s pour 36 créneaux), critique 0.11 s (≤30.0 s), exports+relecture MIDI 0.019 s (budget publié : aucun) ; wall sous-processus 1.767 s (timeout 60.0 s). Within budgets publiés = True.
- MIDI relu : 2925 o, program_change=True, note_on 348, événements 348.

| Section | Créneaux | Génériques | Part | Positions génériques (dans la section) | Origines vocabulaire/générique | Pilotantes |
|---|---:|---:|---:|---|---:|---|
| `S1` | 12 | 4 | 0.3333 | `[0, 3, 6, 9]` | 8/4 | `['cadence_schema_arrivee', 'schema_predominant_dominante']` |
| `S2` | 12 | 5 | 0.4167 | `[0, 3, 6, 9, 10]` | 7/5 | `['cadence_schema_arrivee', 'schema_predominant_dominante']` |
| `S3` | 12 | 3 | 0.25 | `[0, 3, 6]` | 9/3 | `['cadence_schema_arrivee', 'schema_predominant_dominante']` |

## Pièce moderne r49 — rondo flûte/guitare/piano, 40 créneaux

- Vocabulaire par défaut : `sources.vocabulary.status`=`loaded` ; plan `proposed` (executable=True), réalisation `proposed`, critique `ok` (blocking=[]).
- Génériques : **15 / 40** (part 0.375) — référence r49 15/40, identique=True. Positions globales : `[0, 3, 6, 8, 11, 14, 16, 19, 22, 24, 27, 30, 32, 35, 36]`.
- Unités pilotantes (accords d'origine `vocabulary`) : `['cadence_schema_arrivee', 'schema_predominant_dominante']` ; citées : `['cadence_schema_arrivee', 'schema_predominant_dominante']`.
- Temps : intent 0.0 s (budget publié : aucun), plan 0.068 s (≤10.0 s), symbolique 1.306 s (≤5.0 s pour 40 créneaux), critique 0.129 s (≤30.0 s), exports+relecture MIDI 0.026 s (budget publié : aucun) ; wall sous-processus 1.854 s (timeout 60.0 s). Within budgets publiés = True.
- MIDI relu : 3885 o, program_change=True, note_on 448, événements 448.

| Section | Créneaux | Génériques | Part | Positions génériques (dans la section) | Origines vocabulaire/générique | Pilotantes |
|---|---:|---:|---:|---|---:|---|
| `S1` | 8 | 3 | 0.375 | `[0, 3, 6]` | 5/3 | `['cadence_schema_arrivee', 'schema_predominant_dominante']` |
| `S2` | 8 | 3 | 0.375 | `[0, 3, 6]` | 5/3 | `['cadence_schema_arrivee', 'schema_predominant_dominante']` |
| `S3` | 8 | 3 | 0.375 | `[0, 3, 6]` | 5/3 | `['cadence_schema_arrivee', 'schema_predominant_dominante']` |
| `S4` | 8 | 3 | 0.375 | `[0, 3, 6]` | 5/3 | `['cadence_schema_arrivee', 'schema_predominant_dominante']` |
| `S5` | 8 | 3 | 0.375 | `[0, 3, 4]` | 5/3 | `['cadence_schema_arrivee', 'schema_predominant_dominante']` |

## Sonate r49 — violon-piano, 96 créneaux (palier prouvé, run lourd unique)

- Vocabulaire par défaut : `sources.vocabulary.status`=`loaded` ; plan `proposed` (executable=True), réalisation `proposed`, critique `ok` (blocking=[]).
- Génériques : **33 / 96** (part 0.3438) — référence r49 33/96, identique=True. Positions globales : `[0, 3, 6, 9, 12, 15, 18, 21, 24, 27, 30, 32, 35, 38, 41, 44, 47, 50, 53, 56, 59, 62, 64, 67, 70, 73, 76, 79, 82, 85, 88, 91, 92]`.
- Unités pilotantes (accords d'origine `vocabulary`) : `['cadence_schema_arrivee', 'schema_predominant_dominante']` ; citées : `['cadence_schema_arrivee', 'schema_predominant_dominante']`.
- Temps : intent 0.0 s (budget publié : aucun), plan 0.105 s (≤10.0 s), symbolique 7.336 s (≤16.0 s pour 96 créneaux), critique 0.205 s (≤30.0 s), exports+relecture MIDI 0.075 s (budget publié : aucun) ; wall sous-processus 8.074 s (timeout 120.0 s). Within budgets publiés = True.
- MIDI relu : 9299 o, program_change=True, note_on 1216, événements 1216.

| Section | Créneaux | Génériques | Part | Positions génériques (dans la section) | Origines vocabulaire/générique | Pilotantes |
|---|---:|---:|---:|---|---:|---|
| `S1` | 32 | 11 | 0.3438 | `[0, 3, 6, 9, 12, 15, 18, 21, 24, 27, 30]` | 21/11 | `['cadence_schema_arrivee', 'schema_predominant_dominante']` |
| `S2` | 32 | 11 | 0.3438 | `[0, 3, 6, 9, 12, 15, 18, 21, 24, 27, 30]` | 21/11 | `['cadence_schema_arrivee', 'schema_predominant_dominante']` |
| `S3` | 32 | 11 | 0.3438 | `[0, 3, 6, 9, 12, 15, 18, 21, 24, 27, 28]` | 21/11 | `['cadence_schema_arrivee', 'schema_predominant_dominante']` |

## Sondes percussions (pures, horodatées)

- `gm_program_for('drums'|'percussion'|'timpani')` = `{'drums': None, 'percussion': None, 'timpani': None}` (aucun programme par défaut) ; `is_percussion_key` = `{'drums': True, 'percussion': True, 'timpani': True}` ; canal percussion (zéro-based) = 9 (non alloué comme programme mélodique).
- `drums_seul` (['drums']) : partie drums voix=`[[]]`, conflits `['declared_part_without_line', 'skeleton_voice_unclaimed_by_declared_parts']` — refus nommé `declared_part_without_line`, aucune ligne de remplissage.
- `piano_et_drums` (['piano', 'drums']) : partie drums voix=`[[]]`, conflits `['declared_part_without_line']` — refus nommé `declared_part_without_line`, aucune ligne de remplissage.
- Temps des sondes : 0.177 s (budget publié : aucun, mesuré).

## Gardes r49 rejouées

- `r49_couverture_guard` : exit=0, wall 0.131 s (timeout 120.0 s) — VERT garde-fou r49: 424/424 documents, 419/419 identites, 78 concept_atteste, 346 lacune_nommee, 279 fragments cites distincts, 16 concepts nouveaux r49, 8 familles.
- `r49_concept_proofs_guard` : exit=0, wall 0.097 s (timeout 120.0 s) — VERT garde-fou r49 preuves : 236 concepts classes (180 prouve, 29 declare_seul, 27 sans_preuve), 62 modernes dont 40 en décision (d), 0 sans classe.
- `r49_vocabulary_guard` : exit=0, wall 0.08 s (timeout 120.0 s) — 2 modernes prouves en unites), 0 hors unites avec decision (d), 0 prouve sans decision ; 49 unites prouvees, 30 relations (25 prouvees citees, 5 hypothese), 185 concepts portes (5 grandfather nommes).

## Dépasseurs nommés (budgets r44/r46)

`[]` — liste vide = aucun dépassement mesuré sur les étapes budgétées ; chaque dépassement éventuel est publié ci-dessus avec sa mesure, jamais absorbé en silence.

## Écarts vs r49 / spec nommés

`[]` — chaque écart (registres, parts generic_unproven, gardes, percussions) y figure avec sa mesure ; liste vide = rejeu identique aux références figées.

## Limites explicites

- Benchmark figé avant promotion totale du chantier 50 : aucune extension de couverture, de vocabulaire ou de génération dans cette tâche ; ces chiffres sont la référence avant, à confronter aux rejeux après promotion.
- La pièce moderne est rejouée sur le chemin structuré direct (Intent → plan → génération → critique → MIDI), sans la conversion audio de la campagne r49 (hors périmètre de ce rejeu borné).
- Aucune acceptation musicale revendiquée : générations `proposed`, écoute hors périmètre de ce benchmark.

Échecs nommés : `[]`. Contrôles : `{'all_four_demands_published': True, 'slots_32_36_40_96': True, 'default_vocabulary_loaded_all': True, 'generic_positions_published_each_section': True, 'all_proposed_critique_ok': True, 'all_midi_program_change_present': True, 'all_step_times_published': True, 'generic_matches_r49_reference': True, 'within_published_budgets_r44_r46': True, 'depasseurs_named_with_measure': True, 'ecarts_named_with_measure': True}`.

JSON machine joint : `r50-benchmark-avant-promotion-totale.json`. MIDI des runs sous `$TMPDIR/r50-benchmark-avant` (purgés sauf `--keep`).
