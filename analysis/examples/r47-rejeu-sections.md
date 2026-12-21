# R47 — Rejeu borné section par section (vocabulaire prouvé → plan → symbolique)

Rejeu par `analysis/validation/r47_replay_sections.py` (sous-processus unique borné, timeout explicite, sans réseau : Intent structuré validé champ par champ → plan au vocabulaire r47 → symbolique → critique → exports MIDI/MusicXML). Création bornée : 12 créneaux (≤ 32, budgets chantier 44), piano, seed 42.

**Statut revendiqué : proposition en attente.** Aucune acceptation musicale n'est revendiquée par ce rejeu ; l'écoute humaine est le chantier 46.

- Vocabulaire consommé : `anamu.composition-vocabulary/1` ; unités explicites demandées et validées : ['texture_couches_synchrones', 'paire_contrepoint_note_contre_note'].
- Plan : `proposed` (executable=True) ; réalisation : `proposed` ; critique : `ok` (blocking=[]).
- Écarts de relecture (concept annoncé non retrouvé, nommés jamais maquillés) : `[]`.

## Temps par étape (budgets chantier 44 ; réanalyse séparée chantier 43)

| Étape | Secondes | Budget |
|---|---:|---|
| intent (structuré, sans LLM) | 0.0 | ~0 (validé champ par champ) |
| plan (vocabulaire chargé) | 0.004 | inclus au rejeu |
| symbolique (generate_realisation) | 0.204 | ≤ 2.0 s (tenu) |
| critique | 0.064 | — |
| exports MIDI/MusicXML | 0.027 | — |
| wall total du rejeu (sous-processus) | 0.67 | timeout explicite 60 s |

## Table d'instanciation section par section

### S1 — `A` (exposition, 6 mesures, clôture open)

- Étiquettes du plan : `['I', 'ii', 'I', 'ii', 'V', 'V']` ; relues (slots) : `['I', 'ii', 'I', 'ii', 'V', 'V']`.
- Unités prouvées consommées : `['cadence_schema_arrivee', 'schema_predominant_dominante']` ; emplacements `generic_unproven` : `[]`.
- Évaluateur : `anamu.harmony.progression.analyze (+ harmony.chords.realize)` ; cadence relue à la fin : `half`.

| # | Accord | Origine | Concept | Preuve |
|---:|---|---|---|---|
| 1 | I | schema_predominant_dominante | `harmony.predominant_path` | `analysis/examples/aug6-witnesses-execution.md:23` |
| 2 | ii | schema_predominant_dominante | `harmony.dominant_continuation` | `analysis/examples/adjacent-cell-sequences.md:3` |
| 3 | I | schema_predominant_dominante | `harmony.predominant_path` | `analysis/examples/aug6-witnesses-execution.md:23` |
| 4 | ii | schema_predominant_dominante | `harmony.dominant_continuation` | `analysis/examples/adjacent-cell-sequences.md:3` |
| 5 | V | schema_predominant_dominante | `harmony.predominant_path` | `analysis/examples/aug6-witnesses-execution.md:23` |
| 6 | V | cadence_schema_arrivee | `form.cadential_trajectory` | `analysis/examples/adjacent-cell-sequences.md:3` |

Relecture des concepts annoncés :

- `harmony.predominant_path` : **retrouve** — étiquette prédominante en tête de section relue dans les slots
- `harmony.dominant_continuation` : **retrouve** — dominante (V) en position d'approche relue dans les slots
- `harmony.cadential_arrival_shape` : **retrouve** — cadence_at_final='half' et slots == étiquettes du plan
- `form.cadential_trajectory` : **retrouve** — trajectoire relue : slots == étiquettes du plan, dans l'ordre, cadence relue 'half'

### S2 — `B` (developpement, 6 mesures, clôture final)

- Étiquettes du plan : `['I', 'ii', 'V', 'ii', 'V', 'I']` ; relues (slots) : `['I', 'ii', 'V', 'ii', 'V', 'I']`.
- Unités prouvées consommées : `['cadence_schema_arrivee', 'schema_predominant_dominante']` ; emplacements `generic_unproven` : `[]`.
- Évaluateur : `anamu.harmony.progression.analyze (+ harmony.chords.realize)` ; cadence relue à la fin : `authentic`.

| # | Accord | Origine | Concept | Preuve |
|---:|---|---|---|---|
| 1 | I | schema_predominant_dominante | `harmony.predominant_path` | `analysis/examples/aug6-witnesses-execution.md:23` |
| 2 | ii | schema_predominant_dominante | `harmony.dominant_continuation` | `analysis/examples/adjacent-cell-sequences.md:3` |
| 3 | V | schema_predominant_dominante | `harmony.predominant_path` | `analysis/examples/aug6-witnesses-execution.md:23` |
| 4 | ii | cadence_schema_arrivee | `form.cadential_trajectory` | `analysis/examples/adjacent-cell-sequences.md:3` |
| 5 | V | cadence_schema_arrivee | `harmony.cadential_arrival_shape` | `analysis/examples/adjacent-cell-sequences.md:3` |
| 6 | I | cadence_schema_arrivee | `form.cadential_trajectory` | `analysis/examples/adjacent-cell-sequences.md:3` |

Relecture des concepts annoncés :

- `harmony.predominant_path` : **retrouve** — étiquette prédominante en tête de section relue dans les slots
- `harmony.dominant_continuation` : **retrouve** — dominante (V) en position d'approche relue dans les slots
- `harmony.cadential_arrival_shape` : **retrouve** — cadence_at_final='authentic' et slots == étiquettes du plan
- `form.cadential_trajectory` : **retrouve** — trajectoire relue : slots == étiquettes du plan, dans l'ordre, cadence relue 'authentic'

## Imbrication horizontale / verticale relue

- Horizontale : la séquence plate des accords relus est celle du plan, section par section ; la cadence de chaque section est relue par l'évaluateur commun (`cadence_at_final` ci-dessus), la finale devant confirmer la cadence visée.
- Verticale/preuve : chaque créneau relu porte ses classes de hauteurs issues de l'évaluateur du domaine (major/mineur : `harmony.chords.realize`) ; la critique du run (`ok`, blocking=[]) confirme l'égalité accords obtenus/attendus sur les créneaux.
- Zones génériques/non prouvées : tout emplacement `generic_unproven` est nommé dans la table ci-dessus (colonne Origine) et dans `generic_unproven_slots` du JSON joint.

## Motifs (statuts réels publiés par le plan)

- Aucun trait retenu dans ce rejeu (recherche non fournie) : aucun motif déclaré, aucun motif promu — journalisé dans le plan.

## Limites explicites

- Création bornée au palier actuel (12 créneaux, piano, seed 42) : le rejeu prouve le chaînage vocabulaire→plan→symbolique→critique à ce palier, pas une qualité musicale.
- Les motifs de trait_index restent declare_only : aucun motif n'est réalisé comme matériau par ce parcours (statut publié dans le plan).
- Relecture = critique_realisation sur les slots générés ; un concept annoncé non retrouvé est nommé en `ecarts`, jamais maquillé en succès.
- Aucune réanalyse complète relancée ici (chantier 43 séparé) ; aucun verdict d'écoute : proposition en attente (chantier 46).

JSON machine joint : `r47-rejeu-sections.json` (même run, champs `sections`, `motifs`, `ecarts`, `timings`, `budgets`). Artefacts lourds du run sous `$TMPDIR/r47-replay-sections` (purgés sauf `--keep`).
