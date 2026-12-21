# R49 — Planificateur : vocabulaire étendu consommé sur le corps entier

Rejeu borné par `analysis/validation/r49_body_consumption_guard.py --campaign` (mêmes demandes que le benchmark figé r49 : benchmark 32, trio 36, sonate 96 créneaux ; Intent structuré, aucun LLM, chemin par défaut sans `vocabulary=` explicite). Le corps des sections est composé en cycles fonctionnels répétés tonique–prédominant–dominante, paires gouvernées par `schema_predominant_dominante` (combinatoire nommée par emplacement), queue de cadence inchangée ; chaque position cite ses unités instanciées dans `instanciation_hv.corps_par_position` (étiquette, collection verticale, groupement métrique, période harmonique — unités étendues r49 comprises). Le repli `_fill_labels` ne survit qu'en zone nommée `generic_unproven` avec motif publié au plan (corps + journal) et au run-report (bloc hv verbatim).

## Avant/après vs benchmark figé (r49-benchmark-avant-promotion)

| Demande | Avant (figé) | Après (corps entier) | Part avant | Part après |
|---|---:|---:|---:|---:|
| Benchmark r48 — sonate violon-piano, 32 créneaux | 23/32 | 11/32 | 0.7188 | 0.3438 |
| Trio r46 — violon/violoncelle/piano, 36 créneaux | 25/36 | 12/36 | 0.6944 | 0.3333 |
| Sonate r48/r46 — violon-piano, 96 créneaux (palier prouvé) | 85/96 | 33/96 | 0.8854 | 0.3438 |

## Détail par demande

### Benchmark r48 — sonate violon-piano, 32 créneaux

- Plan `proposed`, réalisation `proposed`, critique `ok` ; contrôle corps strict r49 : errors=`[]`.
- Unités citées par position (corps entier) : `['cadence_schema_arrivee', 'grille_notation_metrique', 'r49_collections_hauteurs_regions', 'r49_metrique_hierarchie_groupement', 'r49_rythme_periodes_subdivisions', 'schema_predominant_dominante', 'sonorite_classes_hauteurs']` ; pilotantes étiquette : `['cadence_schema_arrivee', 'schema_predominant_dominante']`.
- Corps : prouvés=21, génériques=11 (positions globales génériques : `[0, 3, 6, 9, 11, 14, 17, 20, 22, 25, 28]`).
- Temps : intent_seconds=0.0 s, plan_seconds=0.099 s, symbolic_seconds=1.055 s, critique_seconds=0.108 s, exports_seconds=0.023 s ; budgets r44/r46 : plan ≤10 s, symbolique par palier (voir JSON `budgets_seconds`), critique ≤30 s ; within_published_budgets=True.

| Section | Créneaux | Génériques | Positions génériques | Étiquettes |
|---|---:|---:|---|---|
| `S1` (exposition) | 11 | 4 | `[0, 3, 6, 9]` | `['I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'V']` |
| `S2` (developpement) | 11 | 4 | `[0, 3, 6, 9]` | `['I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'V7/II', 'ii']` |
| `S3` (reexposition) | 10 | 3 | `[0, 3, 6]` | `['I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I']` |

### Trio r46 — violon/violoncelle/piano, 36 créneaux

- Plan `proposed`, réalisation `proposed`, critique `ok` ; contrôle corps strict r49 : errors=`[]`.
- Unités citées par position (corps entier) : `['cadence_schema_arrivee', 'grille_notation_metrique', 'r49_collections_hauteurs_regions', 'r49_metrique_hierarchie_groupement', 'r49_rythme_periodes_subdivisions', 'schema_predominant_dominante', 'sonorite_classes_hauteurs']` ; pilotantes étiquette : `['cadence_schema_arrivee', 'schema_predominant_dominante']`.
- Corps : prouvés=24, génériques=12 (positions globales génériques : `[0, 3, 6, 9, 12, 15, 18, 21, 22, 24, 27, 30]`).
- Temps : intent_seconds=0.0 s, plan_seconds=0.043 s, symbolic_seconds=1.272 s, critique_seconds=0.112 s, exports_seconds=0.019 s ; budgets r44/r46 : plan ≤10 s, symbolique par palier (voir JSON `budgets_seconds`), critique ≤30 s ; within_published_budgets=True.

| Section | Créneaux | Génériques | Positions génériques | Étiquettes |
|---|---:|---:|---|---|
| `S1` (A) | 12 | 4 | `[0, 3, 6, 9]` | `['I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V']` |
| `S2` (B) | 12 | 5 | `[0, 3, 6, 9, 10]` | `['I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'ii']` |
| `S3` (A) | 12 | 3 | `[0, 3, 6]` | `['I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'ii', 'V', 'I']` |

### Sonate r48/r46 — violon-piano, 96 créneaux (palier prouvé)

- Plan `proposed`, réalisation `proposed`, critique `ok` ; contrôle corps strict r49 : errors=`[]`.
- Unités citées par position (corps entier) : `['cadence_schema_arrivee', 'grille_notation_metrique', 'r49_collections_hauteurs_regions', 'r49_metrique_hierarchie_groupement', 'r49_rythme_periodes_subdivisions', 'schema_predominant_dominante', 'sonorite_classes_hauteurs']` ; pilotantes étiquette : `['cadence_schema_arrivee', 'schema_predominant_dominante']`.
- Corps : prouvés=63, génériques=33 (positions globales génériques : `[0, 3, 6, 9, 12, 15, 18, 21, 24, 27, 30, 32, 35, 38, 41, 44, 47, 50, 53, 56, 59, 62, 64, 67, 70, 73, 76, 79, 82, 85, 88, 91, 92]`).
- Temps : intent_seconds=0.0 s, plan_seconds=0.106 s, symbolic_seconds=7.259 s, critique_seconds=0.21 s, exports_seconds=0.079 s ; budgets r44/r46 : plan ≤10 s, symbolique par palier (voir JSON `budgets_seconds`), critique ≤30 s ; within_published_budgets=True.

| Section | Créneaux | Génériques | Positions génériques | Étiquettes |
|---|---:|---:|---|---|
| `S1` (exposition) | 32 | 11 | `[0, 3, 6, 9, 12, 15, 18, 21, 24, 27, 30]` | `['I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'V']` |
| `S2` (developpement) | 32 | 11 | `[0, 3, 6, 9, 12, 15, 18, 21, 24, 27, 30]` | `['I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'V7/II', 'ii']` |
| `S3` (reexposition) | 32 | 11 | `[0, 3, 6, 9, 12, 15, 18, 21, 24, 27, 28]` | `['I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'ii', 'V', 'I']` |

## Dépasseurs nommés (budgets r44/r46)

`[]`

## Lecture honnête

- La baisse des génériques vient uniquement des cycles répétés prédominant→dominante gouvernés (chaque emplacement promu porte sa `combinatoire_gouvernante` et passe la congruence rôle/étiquette du garde r49), jamais d'un relabeling : les contre-cas « alternance mécanique labellée prouvée » restent rouges nommément.
- Restent génériques nommés avec motif : les ancres toniques de cycle de chaque section, un prédominant de parité isolé quand la queue n'ouvre pas par la dominante, et les étiquettes insérées par la chaîne de modulation (gouvernées au niveau section).
- Aucune acceptation musicale revendiquée : générations `proposed` relues par la critique du produit, écoute séparée.

Conclusion : `baisse des generiques uniquement par cycles gouvernes verifies (check_plan_r49 vert sur chaque demande), jamais par relabeling`. JSON machine joint : `r49-planificateur-corps-entier.json`.
