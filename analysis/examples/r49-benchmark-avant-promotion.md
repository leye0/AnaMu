# R49 — Benchmark figé avant promotion totale

Rejeu borné par `analysis/validation/r49_benchmark_before.py` (sous-processus séquentiels timeoutés, un seul run lourd à la fois, aucun réseau, aucun LLM : Intent structuré → `build_composition_plan` sans `vocabulary=` explicite — défaut produit de `compose()` depuis r48 — → génération bornée → critique → MIDI relu). **Aucun code produit modifié** : ce benchmark fige la consommation actuelle avant toute extension de couverture/vocabulaire du chantier 49.

- Commande unique de reproduction : `timeout 300 python3 analysis/validation/r49_benchmark_before.py` (commit de départ `271ea8e5155e50f3500834d08dff0b9ec854f555`, seed 42).
- Budgets confrontés (publiés r44/r46, `anamu.composition-time-budgets/2`) : symbolique ≤2,0 s (≤16 créneaux) / ≤5,0 s (17-32) / ≤5,0 s (33-64) / ≤16,0 s (65-120) ; plan ≤10,0 s ; critique ≤30,0 s. Intent structuré et exports MIDI : aucun budget publié séparé — mesurés, non imputés.
- Référence r48 comparable : sonate 85/96, trio 25/36, benchmark 32 créneaux 23/32.

## Benchmark r48 — sonate violon-piano, 32 créneaux

- Vocabulaire par défaut : `sources.vocabulary.status`=`loaded` ; plan `proposed` (executable=True), réalisation `proposed`, critique `ok` (blocking=[]).
- Génériques : **23 / 32** (part 0.7188) — référence r48 23/32, identique=True. Positions globales : `[0, 1, 2, 3, 4, 5, 6, 7, 8, 11, 12, 13, 14, 15, 16, 17, 18, 19, 22, 23, 24, 25, 26]`.
- Unités pilotantes (accords d'origine `vocabulary`) : `['cadence_schema_arrivee', 'schema_predominant_dominante']` ; citées : `['cadence_schema_arrivee', 'schema_predominant_dominante']`.
- Temps : intent 0.0 s (budget publié : aucun), plan 1.037 s (≤10.0 s), symbolique 1.247 s (≤5.0 s pour 32 créneaux), critique 0.9 s (≤30.0 s), exports+relecture MIDI 0.027 s (budget publié : aucun) ; wall sous-processus 6.755 s (timeout 60.0 s). Within budgets publiés = True.
- MIDI relu : 3131 o, program_change=True, note_on 402, événements 402.

| Section | Créneaux | Génériques | Part | Positions génériques (dans la section) | Origines vocabulaire/générique | Pilotantes |
|---|---:|---:|---:|---|---:|---|
| `S1` | 11 | 9 | 0.8182 | `[0, 1, 2, 3, 4, 5, 6, 7, 8]` | 2/9 | `['cadence_schema_arrivee', 'schema_predominant_dominante']` |
| `S2` | 11 | 9 | 0.8182 | `[0, 1, 2, 3, 4, 5, 6, 7, 8]` | 2/9 | `['cadence_schema_arrivee', 'schema_predominant_dominante']` |
| `S3` | 10 | 5 | 0.5 | `[0, 1, 2, 3, 4]` | 5/5 | `['cadence_schema_arrivee', 'schema_predominant_dominante']` |

## Trio r46 — violon/violoncelle/piano, 36 créneaux

- Vocabulaire par défaut : `sources.vocabulary.status`=`loaded` ; plan `proposed` (executable=True), réalisation `proposed`, critique `ok` (blocking=[]).
- Génériques : **25 / 36** (part 0.6944) — référence r48 25/36, identique=True. Positions globales : `[0, 1, 2, 3, 4, 5, 6, 7, 8, 12, 13, 14, 15, 16, 17, 18, 19, 20, 24, 25, 26, 27, 28, 29, 30]`.
- Unités pilotantes (accords d'origine `vocabulary`) : `['cadence_schema_arrivee', 'schema_predominant_dominante']` ; citées : `['cadence_schema_arrivee', 'schema_predominant_dominante']`.
- Temps : intent 0.0 s (budget publié : aucun), plan 0.042 s (≤10.0 s), symbolique 0.825 s (≤5.0 s pour 36 créneaux), critique 0.104 s (≤30.0 s), exports+relecture MIDI 0.019 s (budget publié : aucun) ; wall sous-processus 2.697 s (timeout 60.0 s). Within budgets publiés = True.
- MIDI relu : 2925 o, program_change=True, note_on 348, événements 348.

| Section | Créneaux | Génériques | Part | Positions génériques (dans la section) | Origines vocabulaire/générique | Pilotantes |
|---|---:|---:|---:|---|---:|---|
| `S1` | 12 | 9 | 0.75 | `[0, 1, 2, 3, 4, 5, 6, 7, 8]` | 3/9 | `['cadence_schema_arrivee', 'schema_predominant_dominante']` |
| `S2` | 12 | 9 | 0.75 | `[0, 1, 2, 3, 4, 5, 6, 7, 8]` | 3/9 | `['cadence_schema_arrivee', 'schema_predominant_dominante']` |
| `S3` | 12 | 7 | 0.5833 | `[0, 1, 2, 3, 4, 5, 6]` | 5/7 | `['cadence_schema_arrivee', 'schema_predominant_dominante']` |

## Sonate r48/r46 — violon-piano, 96 créneaux (palier prouvé)

- Vocabulaire par défaut : `sources.vocabulary.status`=`loaded` ; plan `proposed` (executable=True), réalisation `proposed`, critique `ok` (blocking=[]).
- Génériques : **85 / 96** (part 0.8854) — référence r48 85/96, identique=True. Positions globales : `[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90]`.
- Unités pilotantes (accords d'origine `vocabulary`) : `['cadence_schema_arrivee', 'schema_predominant_dominante']` ; citées : `['cadence_schema_arrivee', 'schema_predominant_dominante']`.
- Temps : intent 0.0 s (budget publié : aucun), plan 0.095 s (≤10.0 s), symbolique 8.209 s (≤16.0 s pour 96 créneaux), critique 0.19 s (≤30.0 s), exports+relecture MIDI 0.079 s (budget publié : aucun) ; wall sous-processus 8.921 s (timeout 120.0 s). Within budgets publiés = True.
- MIDI relu : 9299 o, program_change=True, note_on 1216, événements 1216.

| Section | Créneaux | Génériques | Part | Positions génériques (dans la section) | Origines vocabulaire/générique | Pilotantes |
|---|---:|---:|---:|---|---:|---|
| `S1` | 32 | 29 | 0.9062 | `[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28]` | 3/29 | `['cadence_schema_arrivee', 'schema_predominant_dominante']` |
| `S2` | 32 | 29 | 0.9062 | `[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28]` | 3/29 | `['cadence_schema_arrivee', 'schema_predominant_dominante']` |
| `S3` | 32 | 27 | 0.8438 | `[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26]` | 5/27 | `['cadence_schema_arrivee', 'schema_predominant_dominante']` |

## Dépasseurs nommés (budgets r44/r46)

`[]` — liste vide = aucun dépassement mesuré sur les étapes budgétées ; chaque dépassement éventuel est publié ci-dessus avec sa mesure, jamais absorbé en silence.

## Limites explicites

- Benchmark figé avant promotion : aucune extension de couverture ou de vocabulaire dans cette tâche ; les parts ci-dessus sont la référence avant à confronter aux rejeux après promotion.
- La « pièce moderne de référence bout en bout » du chantier 49 n'est pas définie dans le dépôt à cette date (tâche de couverture ultérieure) : ce benchmark fige les trois demandes comparables nommées par la spec r49 (benchmark 32, trio 36, sonate 96). La pièce moderne devra être rejouée sur le même chemin et confrontée à ces chiffres.
- Aucune acceptation musicale revendiquée : générations `proposed`, écoute hors périmètre de ce benchmark.

Échecs nommés : `[]`. Contrôles : `{'all_three_demands_published': True, 'slots_32_36_96': True, 'default_vocabulary_loaded_all': True, 'generic_counts_match_r48_reference': True, 'generic_positions_published_each_section': True, 'pilot_units_published_each_demand': True, 'all_proposed_critique_ok': True, 'all_midi_program_change_present': True, 'all_step_times_published': True, 'within_published_budgets_r44_r46': True, 'depasseurs_named_with_measure': True}`.

JSON machine joint : `r49-benchmark-avant-promotion.json`. MIDI des runs sous `$TMPDIR/r49-benchmark-avant` (purgés sauf `--keep`).
