# R48 — Benchmark figé avant branchement : défaut produit vs explicite

Rejeu borné par `analysis/validation/r48_benchmark_before.py` (sous-processus séquentiels timeoutés, un seul run lourd à la fois, aucun réseau, aucun LLM : Intent sonate violon-piano structuré → `build_composition_plan` → génération bornée → critique → MIDI relu). Même demande pour les deux variantes (sha256 Intent canonique identique vérifié au JSON) ; **aucun code produit modifié** — ce benchmark fige l'état avant le branchement par défaut du vocabulaire r47 dans le planificateur.

- Demande : sonate violon+piano, sol majeur, traits `['modulation', 'cadence_authentique']`, figuration par section `{'S1': {'violin': 'arpege', 'piano': 'plaque'}, 'S2': {'violin': 'passage', 'piano': 'pulsation'}, 'S3': {'violin': 'arpege', 'piano': 'arpege'}}`, seed 42.
- Référence : 32 créneaux (palier ≤ 32, budget symbolique 5,0 s). Sonde nommée au palier prouvé r46 : 96 créneaux (budget 16,0 s), lancée seulement sous garde temps — voir § Sonde.

## Variante par défaut (produit actuel : aucun `vocabulary=`)

- Vocabulaire : `sources.vocabulary.status` = `loaded` (schéma `anamu.composition-vocabulary/2`) ; plan `proposed` (executable=True), réalisation `proposed`, critique `ok` (blocking=[]).
- Slots génériques : **23 / 32** (part 0.7188) ; unités pilotantes (accords d'origine `vocabulary`) : `['cadence_schema_arrivee', 'schema_predominant_dominante']` ; unités citées (`vocabulary_citations`) : `['cadence_schema_arrivee', 'schema_predominant_dominante']`.
- Motifs : statuts `[]` (0 motif(s) ; régime r47 `declare_only` pour tout motif de trait — aucun trait fourni sur ce chemin structuré).
- Densité : 402 événements / 32 créneaux = 12.5625 événement(s)/créneau (squelette 128, figurés 274) ; patrons actifs `{'arpege': 204, 'passage': 33, 'plaque': 33, 'pulsation': 132}` ; onsets distincts 150.
- MIDI exporté relu : type 1, 2 piste(s), `program_change` présents = True ([{'track': 0, 'channel': 0, 'program': 0}, {'track': 1, 'channel': 1, 'program': 40}]), note_on 402, 3131 o.
- Temps : intent 0.0 s, plan 0.102 s, symbolique 1.3 s (budget 5.0 s, tenu=True), critique 0.096 s, exports+relecture MIDI 0.022 s ; wall sous-processus 1.967 s (timeout 60.0 s).

## Variante explicite (`vocabulary=` registre r47 versionné)

- Vocabulaire : `sources.vocabulary.status` = `loaded` (schéma `anamu.composition-vocabulary/2`) ; plan `proposed` (executable=True), réalisation `proposed`, critique `ok` (blocking=[]).
- Slots génériques : **23 / 32** (part 0.7188) ; unités pilotantes (accords d'origine `vocabulary`) : `['cadence_schema_arrivee', 'schema_predominant_dominante']` ; unités citées (`vocabulary_citations`) : `['cadence_schema_arrivee', 'schema_predominant_dominante']`.
- Motifs : statuts `[]` (0 motif(s) ; régime r47 `declare_only` pour tout motif de trait — aucun trait fourni sur ce chemin structuré).
- Densité : 402 événements / 32 créneaux = 12.5625 événement(s)/créneau (squelette 128, figurés 274) ; patrons actifs `{'arpege': 204, 'passage': 33, 'plaque': 33, 'pulsation': 132}` ; onsets distincts 150.
- MIDI exporté relu : type 1, 2 piste(s), `program_change` présents = True ([{'track': 0, 'channel': 0, 'program': 0}, {'track': 1, 'channel': 1, 'program': 40}]), note_on 402, 3131 o.
- Temps : intent 0.0 s, plan 0.09 s, symbolique 1.204 s (budget 5.0 s, tenu=True), critique 0.098 s, exports+relecture MIDI 0.022 s ; wall sous-processus 1.753 s (timeout 60.0 s).

## Côte à côte — référence 32 créneaux

| Mesure | Défaut produit | Explicite |
|---|---|---|
| sources.vocabulary.status | loaded | loaded |
| slots génériques generic_unproven | 23/32 | 23/32 |
| part générique | 0.7188 | 0.7188 |
| unités pilotantes (accords) | 2 | 2 |
| unités citées (citations) | 2 | 2 |
| événements/créneau | 12.5625 | 12.5625 |
| program_change au MIDI | True | True |
| temps intent (s) | 0.0 | 0.0 |
| temps plan (s) | 0.102 | 0.09 |
| temps symbolique (s) | 1.3 | 1.204 |
| temps critique (s) | 0.096 | 0.098 |
| temps exports+relecture MIDI (s) | 0.022 | 0.022 |
| wall sous-processus (s) | 1.967 | 1.753 |

## Détail par section — défaut produit

- `S1` (11 créneaux) : `chord_label_fill`=`mixte_9_generic_unproven`, génériques 9/11 (part 0.8182), origines {'vocabulary': 2, 'generic_unproven': 9}, pilotantes `['cadence_schema_arrivee', 'schema_predominant_dominante']`, citées `['cadence_schema_arrivee', 'schema_predominant_dominante']`, figuration `{'piano': 'plaque', 'violin': 'arpege'}`.
- `S2` (11 créneaux) : `chord_label_fill`=`mixte_9_generic_unproven`, génériques 9/11 (part 0.8182), origines {'vocabulary': 2, 'generic_unproven': 9}, pilotantes `['cadence_schema_arrivee', 'schema_predominant_dominante']`, citées `['cadence_schema_arrivee', 'schema_predominant_dominante']`, figuration `{'piano': 'pulsation', 'violin': 'passage'}`.
- `S3` (10 créneaux) : `chord_label_fill`=`mixte_5_generic_unproven`, génériques 5/10 (part 0.5), origines {'vocabulary': 5, 'generic_unproven': 5}, pilotantes `['cadence_schema_arrivee', 'schema_predominant_dominante']`, citées `['cadence_schema_arrivee', 'schema_predominant_dominante']`, figuration `{'piano': 'arpege', 'violin': 'arpege'}`.

## Détail par section — explicite

- `S1` (11 créneaux) : `chord_label_fill`=`mixte_9_generic_unproven`, génériques 9/11 (part 0.8182), origines {'vocabulary': 2, 'generic_unproven': 9}, pilotantes `['cadence_schema_arrivee', 'schema_predominant_dominante']`, citées `['cadence_schema_arrivee', 'schema_predominant_dominante']`, figuration `{'piano': 'plaque', 'violin': 'arpege'}`.
- `S2` (11 créneaux) : `chord_label_fill`=`mixte_9_generic_unproven`, génériques 9/11 (part 0.8182), origines {'vocabulary': 2, 'generic_unproven': 9}, pilotantes `['cadence_schema_arrivee', 'schema_predominant_dominante']`, citées `['cadence_schema_arrivee', 'schema_predominant_dominante']`, figuration `{'piano': 'pulsation', 'violin': 'passage'}`.
- `S3` (10 créneaux) : `chord_label_fill`=`mixte_5_generic_unproven`, génériques 5/10 (part 0.5), origines {'vocabulary': 5, 'generic_unproven': 5}, pilotantes `['cadence_schema_arrivee', 'schema_predominant_dominante']`, citées `['cadence_schema_arrivee', 'schema_predominant_dominante']`, figuration `{'piano': 'arpege', 'violin': 'arpege'}`.

## Sonde au palier prouvé (96 créneaux, nommée)

- **default** : vocabulaire `loaded`, génériques 85/96 (part 0.8854), symbolique 8.24 s / budget 16.0 s, 12.6667 événement(s)/créneau, program_change=True.
- **explicit** : vocabulaire `loaded`, génériques 85/96 (part 0.8854), symbolique 8.168 s / budget 16.0 s, 12.6667 événement(s)/créneau, program_change=True.

## Limites explicites

- Benchmark figé AVANT branchement : aucune correction produit dans cette tâche ; l'écart défaut/explicite est la référence à résorber ensuite.
- Chemin structuré pur (aucun trait fourni) : `motifs_and_transformations` est vide dans les deux variantes ; le régime r47 (tout motif de trait reste `declare_only`, jamais réalisé comme matériau) est publié tel quel, non exercé ici faute de traits.
- Sur le chemin par défaut, les unités de section/figuration restent citées (`vocabulary_unit_details`) via le chargement interne du registre pour ces blocs, alors que `sources.vocabulary.status` vaut `not_loaded` et que les étiquettes d'accords sont intégralement `generic_unproven` — publié par section au JSON, non maquillé.
- Aucune acceptation musicale revendiquée : générations `proposed`, écoute hors périmètre de ce benchmark.

Échecs nommés : `[]`. Contrôles : `{'same_demand_intent_sha': True, 'same_slots_and_sections': True, 'default_vocabulary_loaded': True, 'explicit_vocabulary_loaded': True, 'default_equals_explicit_chords': True, 'default_generic_slots_nonempty': True, 'default_no_vocabulary_prouve_r47': True, 'default_chord_label_fill_honest': True, 'default_has_pilot_units': True, 'both_proposed_critique_ok': True, 'both_midi_program_change_present': True, 'both_symbolic_within_budget': True, 'motifs_published_both': True, 'default_hv_hv_present_each_section': True, 'default_hv_hv_nine_levels_each': True, 'default_hv_hv_pilot_citations_verifiable': True, 'default_hv_hv_contacts_marked_with_evidence': True, 'default_hv_hv_generic_zones_named_and_counted': True, 'default_hv_hv_imitation_motif_not_claimed_unproven': True, 'default_hv_hv_context_not_counted_instantiated': True, 'default_hv_hv_run_block_counter': True, 'explicit_hv_hv_present_each_section': True, 'explicit_hv_hv_nine_levels_each': True, 'explicit_hv_hv_pilot_citations_verifiable': True, 'explicit_hv_hv_contacts_marked_with_evidence': True, 'explicit_hv_hv_generic_zones_named_and_counted': True, 'explicit_hv_hv_imitation_motif_not_claimed_unproven': True, 'explicit_hv_hv_context_not_counted_instantiated': True, 'explicit_hv_hv_run_block_counter': True}`.

JSON machine joint : `r48-benchmark-avant-consommation.json`. MIDI des runs sous `$TMPDIR/r48-benchmark-avant` (purgés sauf `--keep`).
