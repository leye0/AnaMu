# Inventaire du langage de composition — concepts prouvés et modules jamais branchés (chantier 47)

Registre machine : `analysis/knowledge/composition_inventory.json` (construit uniquement
depuis la matière déjà analysée du dépôt ; aucun run d'analyse d'œuvre, aucun réseau,
aucune modification de `concepts.json` ni des détecteurs dans cette tâche).

## Méthode et bornes

- Concepts : les 220 `concept_id` de `analysis/knowledge/concepts.json`, classés une fois chacun.
  `prouve` exige détecteur(s) dans le dict `DETECTORS` (41 noms) avec `detector_version=1`
  (`analysis/anamu_analysis/detectors.py:133`, `finding()`) **et** au moins une preuve
  d'exécution existante citée (`evidence_refs` vers `analysis/examples/*.md` ou
  `analysis/validation/*.py`, avec ligne). `declare_seul` : déclaré avec détecteur(s),
  sans preuve d'exécution citée trouvée dans la recherche bornée. `sans_preuve` : aucun
  détecteur au registre — jamais promu sur la seule présence au registre.
- Modules : graphe d'imports statique **de niveau module** (top-level) sur les 375 fichiers
  `.py` de `anamu_analysis` et `anamu`. Racines : `anamu_analysis.detectors`+`engine` et
  `anamu.composition_plan`/`composition_generation`/`composition_product`/`composition_intent`/`rendering`.
  « Jamais branché » = non atteint depuis l'union des deux racines en top-level ;
  `lazy_reachable` signale une atteinte seulement via un import dans une fonction.
  Points d'entrée/infra nommés (`__main__`, `cli`, `report_main`, modules `example`)
  exemptés, listés au registre sans décision. Aucun fichier supprimé.
- Limite honnête : la recherche de preuves est bornée aux premières mentions ;
  un concept `declare_seul` peut avoir une preuve non retrouvée par ces jetons —
  il n'est pas promu pour autant. Le statut est un inventaire, pas un jugement musical nouveau.

## Comptages (égaux au registre)

- Concepts : 220 = prouve 188 + declare_seul 21 + sans_preuve 11.
- Détecteurs `DETECTORS` : 41 ; concepts sans détecteur : 11.
- Modules : 375 fichiers ; atteignables top-level depuis les racines : 247 ;
  jamais branchés top-level : 128 dont 106 avec décision
  (17 `a_brancher`, 74 `a_retirer_du_langage`,
  15 `hors_perimetre_midi_symbolique`) et 22 exemptés.

## Concepts sans détecteur — toujours `sans_preuve`

`harmony.function`, `harmony.cadence`, `motif.thematic_identity`, `rhythm.accent_grouping`, `rhythm.microtiming`, `orchestration.local_roles`, `orchestration.register`, `sound.masking`, `form.phrase_hierarchy`, `form.adaptive_transition`, `vocal.text_alignment` — dont `sound.masking` : aucun détecteur,
aucune preuve retenue pour ce `concept_id` ; conservés comme déclarés non prouvés
(la mention `harmony.function` dans `plagal-units-execution.md` concerne
`harmony.functional_unit_candidate`, voisin, et ne prouve pas le concept).

## Concepts `declare_seul` (détecteur déclaré, preuve citée non trouvée ici)

`sound.cc64_command_contrast`, `audio.signal_energy`, `audio.relative_envelope_transition`, `audio.spectral_distribution`, `audio.targeted_harmonic_peaks`, `audio.level_and_spectrum_contrast`, `audio.corresponding_signal_residual`, `audio.sum_energy_interaction`, `audio.midi_clock_projection`, `audio.post_release_observed_energy`, `audio.finite_window_decay_thresholds`, `audio.frequency_grid_projection`, `audio.erb_frequency_proximity`, `audio.conditional_spectral_roughness`, `audio.spectral_interval_scan`, `orchestration.conditional_spectral_voicing`, `orchestration.spectral_scenario_sensitivity`, `audio.relative_pulse_recurrence`, `audio.subdivision_energy_relief`, `orchestration.directed_spectral_proximity`, `orchestration.temporal_layer_competition`

## Lecture pour le langage de composition

- Seuls les 188 concepts `prouve` portent un détecteur versionné **et** un témoin
  d'exécution cité : ce sont les seuls promouvables au vocabulaire horizontal/vertical
  au sens de la synthèse du chantier 47, en rejouant section par section leurs
  `evidence_refs` (relations horizontales : motifs, voix, rythmes, formes ;
  verticales : collections, sonorités, contextes tonaux/chromatiques —
  primes par préfixe de `concept_id` au registre).
- Les `declare_seul` restent dans le langage comme **déclarés non prouvés** : utilisables
  comme intention/vocabulaire candidat, jamais comme capacité établie.
- Les `a_brancher` ci-dessous sont les évaluateurs/projections MIDI symboliques
  à brancher explicitement (en top-level) aux racines composition avant toute promotion ;
  aujourd'hui ils ne sont atteints qu'en paresseux ou pas du tout.
- Les `a_retirer_du_langage` restent dans le dépôt (anciens générateurs `anamu.*` et
  projections sans branchement) mais sortent du périmètre du langage ; aucun fichier supprimé.
- Les `hors_perimetre_midi_symbolique` (audio_*, `spectral_pitch`/`spectral_voicing`,
  `microtonal_*`, `midi_pitch_bends`, `realization.*`, `mixdown`) relèvent des voies
  audio/spectrale/microtonale/électroacoustique, hors périmètre MIDI symbolique actuel.

## Décisions par module jamais branché

| Module | Décision | Lazy seulement | Mentions stem.py |
|---|---|---|---|
| `anamu.diminished` | a_retirer_du_langage | non | 0 |
| `anamu.diminished.bridge` | a_retirer_du_langage | non | 1 |
| `anamu.diminished.core` | a_retirer_du_langage | non | 0 |
| `anamu.diminished.interpretation` | a_retirer_du_langage | non | 0 |
| `anamu.diminished.resolution` | a_retirer_du_langage | non | 4 |
| `anamu.diminished.satb` | a_retirer_du_langage | non | 0 |
| `anamu.diminished.spellings` | a_retirer_du_langage | non | 1 |
| `anamu.examples.integration_ops` | a_retirer_du_langage | non | 0 |
| `anamu.examples.reference_ops` | a_retirer_du_langage | non | 0 |
| `anamu.harmony.altered_dominant` | a_retirer_du_langage | non | 2 |
| `anamu.harmony.augmented` | a_retirer_du_langage | non | 0 |
| `anamu.harmony.augmented_midi` | a_retirer_du_langage | non | 0 |
| `anamu.harmony.augmented_notation` | a_retirer_du_langage | non | 0 |
| `anamu.integration.runner` | a_retirer_du_langage | non | 0 |
| `anamu.minor` | a_retirer_du_langage | non | 0 |
| `anamu.minor.collections` | a_retirer_du_langage | non | 1 |
| `anamu.minor.evidence` | a_retirer_du_langage | non | 4 |
| `anamu.minor.inflections` | a_retirer_du_langage | non | 0 |
| `anamu.minor.lines` | a_retirer_du_langage | non | 0 |
| `anamu.minor.repertoire` | a_retirer_du_langage | non | 6 |
| `anamu.mixdown` | hors_perimetre_midi_symbolique | oui | 0 |
| `anamu.rootmotion` | a_retirer_du_langage | oui | 0 |
| `anamu.rootmotion.arrivals` | a_retirer_du_langage | oui | 0 |
| `anamu.rootmotion.compose` | a_retirer_du_langage | oui | 0 |
| `anamu.rootmotion.core` | a_retirer_du_langage | oui | 0 |
| `anamu.rootmotion.parallel` | a_retirer_du_langage | oui | 1 |
| `anamu.rootmotion.symbolic` | a_retirer_du_langage | oui | 0 |
| `anamu.sixfour` | a_retirer_du_langage | non | 0 |
| `anamu.sixfour.bass` | a_retirer_du_langage | non | 0 |
| `anamu.sixfour.classify` | a_retirer_du_langage | non | 1 |
| `anamu.sixfour.concordance` | a_retirer_du_langage | non | 1 |
| `anamu.sixfour.events` | a_retirer_du_langage | non | 1 |
| `anamu.sixfour.figures` | a_retirer_du_langage | non | 1 |
| `anamu.sixfour.pitch` | a_retirer_du_langage | non | 6 |
| `anamu.sixfour.resolution` | a_retirer_du_langage | non | 4 |
| `anamu.sixfour.witness_midi` | a_retirer_du_langage | non | 0 |
| `anamu.sixfour.witness_musicxml` | a_retirer_du_langage | non | 0 |
| `anamu.sonority.confrontation` | a_retirer_du_langage | non | 10 |
| `anamu.sonority.report` | a_retirer_du_langage | non | 1 |
| `anamu.sonority.sequence` | a_retirer_du_langage | oui | 0 |
| `anamu.sonority.voicing` | a_retirer_du_langage | non | 4 |
| `anamu.tonal` | a_retirer_du_langage | oui | 0 |
| `anamu.tonal.borrowing` | a_retirer_du_langage | oui | 0 |
| `anamu.tonal.chords` | a_retirer_du_langage | oui | 0 |
| `anamu.tonal.confrontation` | a_retirer_du_langage | oui | 10 |
| `anamu.tonal.context` | a_retirer_du_langage | oui | 19 |
| `anamu.tonal.degrees` | a_retirer_du_langage | oui | 0 |
| `anamu.tonal.function` | a_retirer_du_langage | oui | 0 |
| `anamu.tonal.journey` | a_retirer_du_langage | oui | 0 |
| `anamu.tonal.modulation` | a_retirer_du_langage | oui | 1 |
| `anamu.tonal.pitch` | a_retirer_du_langage | oui | 6 |
| `anamu.tonicization` | a_retirer_du_langage | oui | 0 |
| `anamu.tonicization.bridge_harmony` | a_retirer_du_langage | non | 0 |
| `anamu.tonicization.bridge_tonal` | a_retirer_du_langage | non | 0 |
| `anamu.tonicization.confrontation` | a_retirer_du_langage | non | 10 |
| `anamu.tonicization.continuation` | a_retirer_du_langage | oui | 0 |
| `anamu.tonicization.episodes` | a_retirer_du_langage | oui | 1 |
| `anamu.tonicization.pitch` | a_retirer_du_langage | oui | 6 |
| `anamu.tonicization.roman` | a_retirer_du_langage | oui | 0 |
| `anamu.tonicization.secondary` | a_retirer_du_langage | oui | 0 |
| `anamu.tonicization.targets` | a_retirer_du_langage | oui | 0 |
| `anamu.trait_index` | a_brancher | oui | 0 |
| `anamu_analysis.anchored_correspondence` | a_brancher | oui | 0 |
| `anamu_analysis.application_bridge` | a_brancher | oui | 0 |
| `anamu_analysis.attribute_projection` | a_retirer_du_langage | non | 0 |
| `anamu_analysis.audio_comparison` | hors_perimetre_midi_symbolique | oui | 1 |
| `anamu_analysis.audio_persistence` | hors_perimetre_midi_symbolique | oui | 1 |
| `anamu_analysis.audio_pulse` | hors_perimetre_midi_symbolique | oui | 1 |
| `anamu_analysis.audio_relations` | hors_perimetre_midi_symbolique | oui | 4 |
| `anamu_analysis.clock_discovery` | a_brancher | oui | 0 |
| `anamu_analysis.compact_report` | a_brancher | oui | 1 |
| `anamu_analysis.counterpoint_intent` | a_brancher | non | 1 |
| `anamu_analysis.dcml_collections` | a_retirer_du_langage | non | 1 |
| `anamu_analysis.dcml_continuity` | a_brancher | non | 2 |
| `anamu_analysis.harmonic_intent` | a_brancher | oui | 3 |
| `anamu_analysis.harmonic_overview` | a_brancher | oui | 2 |
| `anamu_analysis.independent_grids` | a_retirer_du_langage | non | 0 |
| `anamu_analysis.jazz_grid_io` | a_brancher | non | 1 |
| `anamu_analysis.knowledge_routes` | a_retirer_du_langage | non | 0 |
| `anamu_analysis.layer_exposure` | a_brancher | oui | 3 |
| `anamu_analysis.lilypond_pitch_prefix` | a_retirer_du_langage | non | 0 |
| `anamu_analysis.microtonal_pitch` | hors_perimetre_midi_symbolique | oui | 1 |
| `anamu_analysis.microtonal_score` | hors_perimetre_midi_symbolique | non | 0 |
| `anamu_analysis.midi_pitch_bends` | hors_perimetre_midi_symbolique | oui | 1 |
| `anamu_analysis.motif_lineage_paths` | a_retirer_du_langage | oui | 0 |
| `anamu_analysis.navigation_projection` | a_retirer_du_langage | non | 0 |
| `anamu_analysis.notated_six_four` | a_brancher | oui | 1 |
| `anamu_analysis.notation_counterpoint` | a_retirer_du_langage | oui | 0 |
| `anamu_analysis.note_exposure` | a_brancher | oui | 1 |
| `anamu_analysis.ornament_projection` | a_retirer_du_langage | non | 0 |
| `anamu_analysis.posttonal_counterpoint` | a_brancher | oui | 1 |
| `anamu_analysis.proof_inputs` | a_retirer_du_langage | non | 0 |
| `anamu_analysis.proof_planner` | a_retirer_du_langage | non | 0 |
| `anamu_analysis.realization` | hors_perimetre_midi_symbolique | oui | 0 |
| `anamu_analysis.realization.audio` | hors_perimetre_midi_symbolique | oui | 1 |
| `anamu_analysis.realization.feedback` | hors_perimetre_midi_symbolique | oui | 1 |
| `anamu_analysis.realization.render` | hors_perimetre_midi_symbolique | oui | 1 |
| `anamu_analysis.realization.synth` | hors_perimetre_midi_symbolique | oui | 1 |
| `anamu_analysis.resource_caps` | a_retirer_du_langage | non | 0 |
| `anamu_analysis.run_workspace` | a_brancher | oui | 0 |
| `anamu_analysis.scan` | a_brancher | oui | 0 |
| `anamu_analysis.score_navigation` | a_retirer_du_langage | non | 0 |
| `anamu_analysis.spectral_pitch` | hors_perimetre_midi_symbolique | oui | 4 |
| `anamu_analysis.spectral_voicing` | hors_perimetre_midi_symbolique | oui | 4 |
| `anamu_analysis.traits` | a_brancher | oui | 2 |
| `anamu_analysis.transposition_projection` | a_retirer_du_langage | non | 0 |

## Exemptés (points d'entrée / infra nommés)

`anamu.diminished.__main__`, `anamu.diminished.example`, `anamu.examples`, `anamu.harmony.__main__`, `anamu.harmony.aug6_example`, `anamu.harmony.example`, `anamu.harmony.guides_example`, `anamu.minor.__main__`, `anamu.minor.example`, `anamu.rootmotion.__main__`, `anamu.rootmotion.example`, `anamu.sixfour.__main__`, `anamu.sixfour.example`, `anamu.sonority.__main__`, `anamu.sonority.example`, `anamu.sonority.report_main`, `anamu.tonal.__main__`, `anamu.tonal.example`, `anamu.tonicization.__main__`, `anamu.tonicization.example`, `anamu_analysis.__main__`, `anamu_analysis.cli`

Validation de cette tâche : relecture bornée contre `concepts.json` (220/41, liste des
sans-détecteurs), `python3 -m json.tool` sur le registre, contrôle qu'aucun
`concept_id` promu (`prouve`) n'est absent du registre source et que chaque
`evidence_ref` citée existe avec sa ligne.
