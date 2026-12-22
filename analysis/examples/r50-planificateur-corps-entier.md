# R50 — Planificateur corps entier étendu : métriques changeantes intra-section, silences écrits fins, rôles alternés/solos, gabarits modernes/classiques et figuration par instrument

Rejeu borné par `analysis/validation/r50_body_consumption_guard.py --campaign` (mêmes demandes que le benchmark figé r50 : benchmark 32, trio 36, moderne 40, sonate 96 créneaux ; Intent structuré, aucun LLM, chemin par défaut sans `vocabulary=` explicite). Le corps est composé en cycles fonctionnels répétés gouvernés, ancres toniques de retour gouvernées par `r49_continuation_retour_contextuels` (`form.harmonic_return_context`, combinatoire `retour_dominante_tonique`) ; métriques intra-section, silences datés fins, rôles alternés/solos et figuration par instrument (batterie canal 9 incluse) cités par position dans `instanciation_hv.corps_par_position` (unités r50 prouvées comprises, citations vérifiables au registre). Les gabarits modernes/classiques sont publiés en équivalences nommées de premier rang (`gabarit_annonce`), jamais promus sections détectées (forme chanson non prouvée r50). Toute zone `generic_unproven` restante est nommée avec motif au plan (corps + journal) et au run-report (bloc hv verbatim).

## Avant/après vs benchmark figé (r50-benchmark-avant-promotion-totale)

| Demande | Avant (figé) | Après (corps entier r50) | Part avant | Part après |
|---|---:|---:|---:|---:|
| Benchmark r48/r49 — sonate violon-piano, 32 créneaux | 11/32 | 1/32 | 0.3438 | 0.0312 |
| Trio r46/r49 — violon/violoncelle/piano, 36 créneaux | 12/36 | 0/36 | 0.3333 | 0.0 |
| Pièce moderne r49 — rondo flûte/guitare/piano, 40 créneaux | 15/40 | 0/40 | 0.375 | 0.0 |
| Sonate r49 — violon-piano, 96 créneaux (palier prouvé, run lourd unique) | 33/96 | 1/96 | 0.3438 | 0.0104 |

## Détail par demande

### Benchmark r48/r49 — sonate violon-piano, 32 créneaux

- Plan `proposed`, réalisation `proposed`, critique `ok` ; contrôle corps strict r50 : errors=`[]`.
- Unités citées par position (corps entier) : `['accord_fonction_en_contexte', 'cadence_schema_arrivee', 'grille_notation_metrique', 'r49_collections_hauteurs_regions', 'r49_metrique_hierarchie_groupement', 'r49_rythme_periodes_subdivisions', 'sonorite_classes_hauteurs']` ; pilotantes étiquette : `['accord_fonction_en_contexte', 'cadence_schema_arrivee']`.
- Corps : prouvés=31, génériques=1 (positions globales génériques : `[20]`).
- Temps : intent_seconds=0.0 s, plan_seconds=0.116 s, symbolic_seconds=1.205 s, critique_seconds=0.111 s, exports_seconds=0.022 s ; budgets r44/r46 : plan ≤10 s, symbolique par palier (voir JSON `budgets_seconds`), critique ≤30 s ; within_published_budgets=True.

| Section | Créneaux | Génériques avant | Génériques après | Positions génériques restantes | Étiquettes |
|---|---:|---:|---:|---|---|
| `S1` (exposition) | 11 | 4 | 0 | `[]` | `['I', 'IV', 'I', 'I', 'IV', 'I', 'I', 'IV', 'I', 'I', 'V']` |
| `S2` (developpement) | 11 | 4 | 1 | `[9]` | `['I', 'iii', 'vi', 'I', 'iii', 'vi', 'I', 'iii', 'vi', 'V7/II', 'ii']` |
| `S3` (reexposition) | 10 | 3 | 0 | `[]` | `['vi', 'IV', 'I', 'vi', 'IV', 'I', 'vi', 'ii', 'V', 'I']` |

### Trio r46/r49 — violon/violoncelle/piano, 36 créneaux

- Plan `proposed`, réalisation `proposed`, critique `ok` ; contrôle corps strict r50 : errors=`[]`.
- Unités citées par position (corps entier) : `['accord_fonction_en_contexte', 'cadence_schema_arrivee', 'grille_notation_metrique', 'r49_collections_hauteurs_regions', 'r49_metrique_hierarchie_groupement', 'r49_rythme_periodes_subdivisions', 'sonorite_classes_hauteurs']` ; pilotantes étiquette : `['accord_fonction_en_contexte', 'cadence_schema_arrivee']`.
- Corps : prouvés=36, génériques=0 (positions globales génériques : `[]`).
- Temps : intent_seconds=0.0 s, plan_seconds=0.062 s, symbolic_seconds=1.151 s, critique_seconds=0.113 s, exports_seconds=0.019 s ; budgets r44/r46 : plan ≤10 s, symbolique par palier (voir JSON `budgets_seconds`), critique ≤30 s ; within_published_budgets=True.

| Section | Créneaux | Génériques avant | Génériques après | Positions génériques restantes | Étiquettes |
|---|---:|---:|---:|---|---|
| `S1` (A) | 12 | 4 | 0 | `[]` | `['I', 'IV', 'I', 'I', 'IV', 'I', 'I', 'IV', 'I', 'I', 'IV', 'V']` |
| `S2` (B) | 12 | 5 | 0 | `[]` | `['I', 'iii', 'vi', 'I', 'iii', 'vi', 'I', 'iii', 'vi', 'I', 'iii', 'ii']` |
| `S3` (A) | 12 | 3 | 0 | `[]` | `['vi', 'IV', 'I', 'vi', 'IV', 'I', 'vi', 'IV', 'I', 'ii', 'V', 'I']` |

### Pièce moderne r49 — rondo flûte/guitare/piano, 40 créneaux

- Plan `proposed`, réalisation `proposed`, critique `blocked` ; contrôle corps strict r50 : errors=`[]`.
- Unités citées par position (corps entier) : `['accord_fonction_en_contexte', 'cadence_schema_arrivee', 'grille_notation_metrique', 'r49_collections_hauteurs_regions', 'r49_metrique_hierarchie_groupement', 'r49_rythme_periodes_subdivisions', 'sonorite_classes_hauteurs']` ; pilotantes étiquette : `['accord_fonction_en_contexte', 'cadence_schema_arrivee']`.
- Corps : prouvés=40, génériques=0 (positions globales génériques : `[]`).
- Temps : intent_seconds=0.0 s, plan_seconds=0.097 s, symbolic_seconds=1.484 s, critique_seconds=0.13 s, exports_seconds=0.026 s ; budgets r44/r46 : plan ≤10 s, symbolique par palier (voir JSON `budgets_seconds`), critique ≤30 s ; within_published_budgets=True.

| Section | Créneaux | Génériques avant | Génériques après | Positions génériques restantes | Étiquettes |
|---|---:|---:|---:|---|---|
| `S1` (refrain) | 8 | 3 | 0 | `[]` | `['I', 'IV', 'I', 'I', 'IV', 'I', 'I', 'V']` |
| `S2` (episode-1) | 8 | 3 | 0 | `[]` | `['I', 'iii', 'vi', 'I', 'iii', 'vi', 'I', 'ii']` |
| `S3` (refrain) | 8 | 3 | 0 | `[]` | `['I', 'IV', 'I', 'I', 'IV', 'I', 'I', 'V']` |
| `S4` (episode-2) | 8 | 3 | 0 | `[]` | `['I', 'IV', 'I', 'I', 'IV', 'I', 'I', 'ii']` |
| `S5` (refrain) | 8 | 3 | 0 | `[]` | `['I', 'iii', 'vi', 'I', 'iii', 'ii', 'V', 'I']` |

### Sonate r49 — violon-piano, 96 créneaux (palier prouvé, run lourd unique)

- Plan `proposed`, réalisation `proposed`, critique `ok` ; contrôle corps strict r50 : errors=`[]`.
- Unités citées par position (corps entier) : `['accord_fonction_en_contexte', 'cadence_schema_arrivee', 'grille_notation_metrique', 'r49_collections_hauteurs_regions', 'r49_metrique_hierarchie_groupement', 'r49_rythme_periodes_subdivisions', 'sonorite_classes_hauteurs']` ; pilotantes étiquette : `['accord_fonction_en_contexte', 'cadence_schema_arrivee']`.
- Corps : prouvés=95, génériques=1 (positions globales génériques : `[62]`).
- Temps : intent_seconds=0.0 s, plan_seconds=0.146 s, symbolic_seconds=8.763 s, critique_seconds=0.214 s, exports_seconds=0.079 s ; budgets r44/r46 : plan ≤10 s, symbolique par palier (voir JSON `budgets_seconds`), critique ≤30 s ; within_published_budgets=True.

| Section | Créneaux | Génériques avant | Génériques après | Positions génériques restantes | Étiquettes |
|---|---:|---:|---:|---|---|
| `S1` (exposition) | 32 | 11 | 0 | `[]` | `['I', 'IV', 'I', 'I', 'IV', 'I', 'I', 'IV', 'I', 'I', 'IV', 'I', 'I', 'IV', 'I', 'I', 'IV', 'I', 'I', 'IV', 'I', 'I', 'IV', 'I', 'I', 'IV', 'I', 'I', 'IV', 'I', 'I', 'V']` |
| `S2` (developpement) | 32 | 11 | 1 | `[30]` | `['I', 'iii', 'vi', 'I', 'iii', 'vi', 'I', 'iii', 'vi', 'I', 'iii', 'vi', 'I', 'iii', 'vi', 'I', 'iii', 'vi', 'I', 'iii', 'vi', 'I', 'iii', 'vi', 'I', 'iii', 'vi', 'I', 'iii', 'vi', 'V7/II', 'ii']` |
| `S3` (reexposition) | 32 | 11 | 0 | `[]` | `['vi', 'IV', 'I', 'vi', 'IV', 'I', 'vi', 'IV', 'I', 'vi', 'IV', 'I', 'vi', 'IV', 'I', 'vi', 'IV', 'I', 'vi', 'IV', 'I', 'vi', 'IV', 'I', 'vi', 'IV', 'I', 'vi', 'IV', 'ii', 'V', 'I']` |

## Dépasseurs nommés (budgets r44/r46)

`[]`

## Lecture honnête

- La baisse des génériques vient uniquement des cycles répétés prédominant→dominante gouvernés et des retours toniques gouvernés (chaque emplacement promu porte sa `combinatoire_gouvernante` et passe la congruence rôle/étiquette des gardes r48/r49/r50), jamais d'un relabeling : les contre-cas « alternance mécanique labellée prouvée » et « renommage générique » restent rouges nommément.
- Restent génériques nommés avec motif : l'ancre tonique initiale de chaque section (sans prédécesseur gouverné), un prédominant de parité isolé quand la queue n'ouvre pas par la dominante, et les étiquettes insérées par la chaîne de modulation (gouvernées au niveau section).
- Métriques intra-section, silences datés fins, rôles alternés/solos et gabarits annoncés sont relus par position dans le plan publié par `check_plan_r50` (relecture indépendante du plan, pas seulement du journal) ; la génération date les créneaux avec la métrique effective de leur position et publie les silences fins comme repos datés.
- Aucune acceptation musicale revendiquée : générations `proposed` relues par la critique du produit, écoute séparée.

Conclusion : `baisse des generiques uniquement par cycles gouvernes et retours harmoniques verifies (check_plan_r50 vert sur chaque demande), jamais par relabeling ; metriques intra-section, silences dates, roles et gabarits retrouves par position au plan publie`. JSON machine joint : `r50-planificateur-corps-entier.json`.
