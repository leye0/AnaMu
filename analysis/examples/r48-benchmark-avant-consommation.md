# R48 — Benchmark figé avant branchement : défaut produit vs explicite

Rejeu borné par `analysis/validation/r48_benchmark_before.py` (sous-processus séquentiels timeoutés, un seul run lourd à la fois, aucun réseau, aucun LLM : Intent sonate violon-piano structuré → `build_composition_plan` → génération bornée → critique → MIDI relu). Même demande pour les deux variantes (sha256 Intent canonique identique vérifié au JSON) ; **aucun code produit modifié** — ce benchmark fige l'état avant le branchement par défaut du vocabulaire r47 dans le planificateur.

- Demande : sonate violon+piano, sol majeur, traits `['modulation', 'cadence_authentique']`, figuration par section `{'S1': {'violin': 'arpege', 'piano': 'plaque'}, 'S2': {'violin': 'passage', 'piano': 'pulsation'}, 'S3': {'violin': 'arpege', 'piano': 'arpege'}}`, seed 42.
- Référence : 32 créneaux (palier ≤ 32, budget symbolique 5,0 s). Sonde nommée au palier prouvé r46 : 96 créneaux (budget 16,0 s), lancée seulement sous garde temps — voir § Sonde.

## Variante par défaut (produit actuel : aucun `vocabulary=`)

- Vocabulaire : `sources.vocabulary.status` = `not_loaded` (schéma `None`) ; plan `proposed` (executable=True), réalisation `proposed`, critique `ok` (blocking=[]).
- Slots génériques : **32 / 32** (part 1.0) ; unités pilotantes (accords d'origine `vocabulary`) : `[]` ; unités citées (`vocabulary_citations`) : `[]`.
- Motifs : statuts `[]` (0 motif(s) ; régime r47 `declare_only` pour tout motif de trait — aucun trait fourni sur ce chemin structuré).
- Densité : 402 événements / 32 créneaux = 12.5625 événement(s)/créneau (squelette 128, figurés 274) ; patrons actifs `{'arpege': 204, 'passage': 33, 'plaque': 33, 'pulsation': 132}` ; onsets distincts 150.
- MIDI exporté relu : type 1, 2 piste(s), `program_change` présents = True ([{'track': 0, 'channel': 0, 'program': 0}, {'track': 1, 'channel': 1, 'program': 40}]), note_on 402, 3131 o.
- Temps : intent 0.0 s, plan 0.072 s, symbolique 1.414 s (budget 5.0 s, tenu=True), critique 0.103 s, exports+relecture MIDI 0.025 s ; wall sous-processus 2.036 s (timeout 60.0 s).

## Variante explicite (`vocabulary=` registre r47 versionné)

- Vocabulaire : `sources.vocabulary.status` = `loaded` (schéma `anamu.composition-vocabulary/1`) ; plan `proposed` (executable=True), réalisation `proposed`, critique `ok` (blocking=[]).
- Slots génériques : **0 / 32** (part 0.0) ; unités pilotantes (accords d'origine `vocabulary`) : `['cadence_schema_arrivee', 'schema_predominant_dominante']` ; unités citées (`vocabulary_citations`) : `['cadence_schema_arrivee', 'schema_predominant_dominante']`.
- Motifs : statuts `[]` (0 motif(s) ; régime r47 `declare_only` pour tout motif de trait — aucun trait fourni sur ce chemin structuré).
- Densité : 402 événements / 32 créneaux = 12.5625 événement(s)/créneau (squelette 128, figurés 274) ; patrons actifs `{'arpege': 204, 'passage': 33, 'plaque': 33, 'pulsation': 132}` ; onsets distincts 150.
- MIDI exporté relu : type 1, 2 piste(s), `program_change` présents = True ([{'track': 0, 'channel': 0, 'program': 0}, {'track': 1, 'channel': 1, 'program': 40}]), note_on 402, 3131 o.
- Temps : intent 0.0 s, plan 0.075 s, symbolique 1.265 s (budget 5.0 s, tenu=True), critique 0.091 s, exports+relecture MIDI 0.023 s ; wall sous-processus 1.854 s (timeout 60.0 s).

## Côte à côte — référence 32 créneaux

| Mesure | Défaut produit | Explicite |
|---|---|---|
| sources.vocabulary.status | not_loaded | loaded |
| slots génériques generic_unproven | 32/32 | 0/32 |
| part générique | 1.0 | 0.0 |
| unités pilotantes (accords) | 0 | 2 |
| unités citées (citations) | 0 | 2 |
| événements/créneau | 12.5625 | 12.5625 |
| program_change au MIDI | True | True |
| temps intent (s) | 0.0 | 0.0 |
| temps plan (s) | 0.072 | 0.075 |
| temps symbolique (s) | 1.414 | 1.265 |
| temps critique (s) | 0.103 | 0.091 |
| temps exports+relecture MIDI (s) | 0.025 | 0.023 |
| wall sous-processus (s) | 2.036 | 1.854 |

## Détail par section — défaut produit

- `S1` (11 créneaux) : `chord_label_fill`=`generic_unproven`, génériques 11/11 (part 1.0), origines {'vocabulary': 0, 'generic_unproven': 11}, pilotantes `[]`, citées `[]`, figuration `{'piano': 'plaque', 'violin': 'arpege'}`.
- `S2` (11 créneaux) : `chord_label_fill`=`generic_unproven`, génériques 11/11 (part 1.0), origines {'vocabulary': 0, 'generic_unproven': 11}, pilotantes `[]`, citées `[]`, figuration `{'piano': 'pulsation', 'violin': 'passage'}`.
- `S3` (10 créneaux) : `chord_label_fill`=`generic_unproven`, génériques 10/10 (part 1.0), origines {'vocabulary': 0, 'generic_unproven': 10}, pilotantes `[]`, citées `[]`, figuration `{'piano': 'arpege', 'violin': 'arpege'}`.

## Détail par section — explicite

- `S1` (11 créneaux) : `chord_label_fill`=`vocabulary_prouve_r47`, génériques 0/11 (part 0.0), origines {'vocabulary': 11, 'generic_unproven': 0}, pilotantes `['cadence_schema_arrivee', 'schema_predominant_dominante']`, citées `['cadence_schema_arrivee', 'schema_predominant_dominante']`, figuration `{'piano': 'plaque', 'violin': 'arpege'}`.
- `S2` (11 créneaux) : `chord_label_fill`=`vocabulary_prouve_r47`, génériques 0/11 (part 0.0), origines {'vocabulary': 11, 'generic_unproven': 0}, pilotantes `['cadence_schema_arrivee', 'schema_predominant_dominante']`, citées `['cadence_schema_arrivee', 'schema_predominant_dominante']`, figuration `{'piano': 'pulsation', 'violin': 'passage'}`.
- `S3` (10 créneaux) : `chord_label_fill`=`vocabulary_prouve_r47`, génériques 0/10 (part 0.0), origines {'vocabulary': 10, 'generic_unproven': 0}, pilotantes `['cadence_schema_arrivee', 'schema_predominant_dominante']`, citées `['cadence_schema_arrivee', 'schema_predominant_dominante']`, figuration `{'piano': 'arpege', 'violin': 'arpege'}`.

## Sonde au palier prouvé (96 créneaux, nommée)

- **default** : vocabulaire `not_loaded`, génériques 96/96 (part 1.0), symbolique 11.115 s / budget 16.0 s, 12.6667 événement(s)/créneau, program_change=True.
- **explicit** : vocabulaire `loaded`, génériques 0/96 (part 0.0), symbolique 8.27 s / budget 16.0 s, 12.6667 événement(s)/créneau, program_change=True.

## Limites explicites

- Benchmark figé AVANT branchement : aucune correction produit dans cette tâche ; l'écart défaut/explicite est la référence à résorber ensuite.
- Chemin structuré pur (aucun trait fourni) : `motifs_and_transformations` est vide dans les deux variantes ; le régime r47 (tout motif de trait reste `declare_only`, jamais réalisé comme matériau) est publié tel quel, non exercé ici faute de traits.
- Sur le chemin par défaut, les unités de section/figuration restent citées (`vocabulary_unit_details`) via le chargement interne du registre pour ces blocs, alors que `sources.vocabulary.status` vaut `not_loaded` et que les étiquettes d'accords sont intégralement `generic_unproven` — publié par section au JSON, non maquillé.
- Aucune acceptation musicale revendiquée : générations `proposed`, écoute hors périmètre de ce benchmark.

Échecs nommés : `[]`. Contrôles : `{'same_demand_intent_sha': True, 'same_slots_and_sections': True, 'default_vocabulary_not_loaded': True, 'default_all_generic': True, 'explicit_vocabulary_loaded': True, 'explicit_less_generic_than_default': True, 'explicit_has_pilot_units': True, 'default_no_pilot_chord_units': True, 'both_proposed_critique_ok': True, 'both_midi_program_change_present': True, 'both_symbolic_within_budget': True, 'motifs_published_both': True}`.

JSON machine joint : `r48-benchmark-avant-consommation.json`. MIDI des runs sous `$TMPDIR/r48-benchmark-avant` (purgés sauf `--keep`).
