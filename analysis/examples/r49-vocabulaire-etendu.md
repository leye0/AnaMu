# r49 — Vocabulaire étendu et hiérarchie complète (synthèse lisible)

Registre machine : `analysis/knowledge/composition_vocabulary.json`
(schéma `anamu.composition-vocabulary/2` conservé — aucun bump /3 nécessaire : l'extension est additive

dans le même schéma accepté, lu par le loader existant sans changement).
Preuves des concepts : `analysis/knowledge/r49-concept-proofs.json` (236 concepts classés).
Décisions r48 : `analysis/knowledge/composition_promotion_decisions.json` (/1, 164 décisions
historisées, non réécrites ; le garde r48 est prolongé pour la fermeture catalogue+promus r49).

## Fermeture des concepts prouvés

- Concepts prouvés r49 : **180**, tous en ≥1 unité prouvée (**0 prouvé sans décision**).
  - 53 déjà en unités r47/r48 relues (preuves d'origine conservées) ;
  - 127 promus en 28 unités `r49_*` ci-dessous, preuve = `preuve_localisee` exacte du registre r49
    (détecteur DETECTORS v1 + témoin du dépôt + span numérique dans l'analyse citée) ;
  - modernes prouvés en unités : 22 ; modernes non prouvés : décision (d) au registre r49 (40).
- Grandfather nommés (5) : concepts en unités r47/r48, `prouve` à l'inventaire mais `declare_seul`
  en classe stricte r49, maintenus sans nouvelle promotion r49 :
  `motif.direct_pitch_transposition`, `memory.within_work_continuation`, `notation.key_events`,
  `rhythm.notated_grid` (moderne, décision d_moderne_sans_span_localise_detecteur_declare au registre),
  `memory.harmonic_expectation_interaction` (rattaché à `phrase_hierarchie_harmonique`, preuve inventaire
  `memory_context` relue ; il reste au catalogue r48 par décision historisée — le loader le classe prouvé d'abord).

## Hiérarchie (niveaux)

- `evenement_note` — événement / note : 8 concepts.
- `temps_pulsion_groupement` — temps, pulsation et groupement métrique (ajout r49) : 16 concepts.
- `sonorite_voicing` — sonorité / voicing : 12 concepts.
- `accord_fonction_en_contexte` — accord / fonction en contexte : 32 concepts.
- `ligne_melodie_tons_etrangers` — ligne / mélodie et tons étrangers : 34 concepts.
- `motif_cellule_transformations` — motif / cellule et transformations : 32 concepts.
- `phrase_unite_fonctionnelle_cadence` — phrase / unité fonctionnelle et cadence : 7 concepts.
- `section_forme_region_tonale` — section / forme et région tonale : 22 concepts.
- `oeuvre_trajectoire` — œuvre / trajectoire : 8 concepts.
- `texture_couches` — texture / couches (transversal, admis car opérateurs prouvés) : 16 concepts.

Nouveau niveau `temps_pulsion_groupement` (16 concepts rythmiques prouvés r49, auparavant sans niveau propre).

## Unités r49 ajoutées (28)

### `r49_symetries_destinations_chromatiques` (accord_fonction_en_contexte) — symétries de sonorités et destinations chromatiques
- Concepts (4) : `harmony.augmented_symmetry`, `harmony.diminished_symmetry`, `harmony.enharmonic_sixth_context`, `harmony.augmented_triad_destinations`
- Détecteurs : chromatic_context, sonority_candidates v1 · Analyses citées : `analysis/examples/adjacent-cell-sequences.md`

### `r49_mixtures_mouvements_fondamentales` (accord_fonction_en_contexte) — mixture modale et chaînes de mouvements de fondamentales
- Concepts (2) : `harmony.modal_mixture`, `harmony.root_motion_chain`
- Détecteurs : tonal_context, tonal_continuation v1 · Analyses citées : `analysis/examples/adjacent-cell-sequences.md`, `analysis/examples/altered-dominant-execution.md`

### `r49_substitutions_preparations_tonales` (accord_fonction_en_contexte) — substitutions, préparations et arrivées déceptives tonales
- Concepts (3) : `harmony.tritone_substitution`, `harmony.neapolitan_preparation`, `harmony.deceptive_mode_arrival`
- Détecteurs : tonal_context v1 · Analyses citées : `analysis/examples/aug6-witnesses-execution.md`

### `r49_jazz_sonorites_etendues` (accord_fonction_en_contexte) — sonorités étendues et dominantes altérées (contexte jazz)
- Concepts (7) : `harmony.extended_chord_scale_candidates`, `harmony.extended_dominant_path`, `harmony.altered_dominant_tension_context`, `harmony.diminished_extended_arrival`, `harmony.third_related_sonorities`, `harmony.layered_triad_context`, `harmony.constant_layer_structure`
- Détecteurs : jazz_voicing_context v1 · Analyses citées : `analysis/examples/altered-dominant-execution.md`

### `r49_jazz_guides_substitutions_cycles` (accord_fonction_en_contexte) — guides, substitutions et cycles fonctionnels (contexte jazz)
- Concepts (6) : `harmony.jazz_guide_arrivals`, `harmony.associated_ii_preparation`, `harmony.reharmonized_invariant_line`, `harmony.functional_cycle_intervention`, `harmony.dominant_context_contrast`, `harmony.multi_sonority_sequence`
- Détecteurs : jazz_voicing_context v1 · Analyses citées : `analysis/examples/altered-dominant-execution.md`

### `r49_jazz_ligne_fond_formules` (ligne_melodie_tons_etrangers) — rôle mélodique sur fond, collection mineure et formules (contexte jazz)
- Concepts (4) : `harmony.melodic_role_against_background`, `harmony.minor_collection_context`, `harmony.formula_variants`, `harmony.beaudet_catalogue_motifs`
- Détecteurs : jazz_voicing_context v1 · Analyses citées : `analysis/examples/altered-dominant-execution.md`

### `r49_harmonie_notation_ecrite` (accord_fonction_en_contexte) — degrés dominants, résolutions de guides et symboles écrits (partition)
- Concepts (4) : `harmony.notated_enharmonic_context`, `harmony.notated_guide_resolution`, `harmony.notated_dominant_degree`, `harmony.written_symbol_context`
- Détecteurs : score_notation_context v1 · Analyses citées : `analysis/examples/composite-harmony-execution.md`

### `r49_collections_hauteurs_regions` (sonorite_voicing) — classes et régions de collections de hauteurs, transformations et paires d'inversion
- Concepts (7) : `pitch.collection_class`, `pitch.collection_transformations`, `pitch.collection_regions_attacks`, `pitch.collection_regions_duration`, `pitch.inversion_pair_evidence`, `pitch.ordered_twelve_attacks`, `pitch.layer_support_contrast`
- Détecteurs : pitch_collection_context, pitch_paired_context v1 · Analyses citées : `analysis/examples/anchor-preserving-figuration.md`

### `r49_contrepoint_ornements_frontieres` (ligne_melodie_tons_etrangers) — ornements, frontières d'articulation, clausula et endpoints modaux
- Concepts (5) : `voices.ornament`, `voices.articulation_boundaries`, `voices.clausula_geometry`, `voices.modal_endpoint_evidence`, `voices.attack_sampled_envelope`
- Détecteurs : contrapuntal_context v1 · Analyses citées : `analysis/examples/contextual-continuation-execution.md`

### `r49_suspensions_retards` (ligne_melodie_tons_etrangers) — suspensions et retards entre paires et unités écrites
- Concepts (4) : `voices.suspension`, `voices.pair_suspension_phases`, `voices.written_suspension_units`, `voices.shared_agent_suspensions`
- Détecteurs : contrapuntal_context, score_counterpoint_context v1 · Analyses citées : `analysis/examples/contextual-continuation-execution.md`, `analysis/examples/ornament-episodes-execution.md`

### `r49_echanges_relations_paire` (ligne_melodie_tons_etrangers) — échanges d'octave/unisson, relation rythmique et dispositions de paire
- Concepts (5) : `voices.octave_exchange`, `voices.unison_order_trajectory`, `voices.rhythmic_relation`, `voices.observed_pair_disposition`, `voices.entry_companion_association`
- Détecteurs : contrapuntal_context, formal_context v1 · Analyses citées : `analysis/examples/adjacent-cell-sequences.md`, `analysis/examples/combined-rewrites-execution.md`, `analysis/examples/contextual-continuation-execution.md`

### `r49_contrepoint_ecrit_partition` (ligne_melodie_tons_etrangers) — intervalles, dissonances, patient/companion et géométrie écrits (partition)
- Concepts (8) : `voices.written_interval_context`, `voices.written_dissonance_trajectories`, `voices.written_patient_network`, `voices.written_companion_associations`, `voices.written_register_exchange`, `voices.written_motion_geometry`, `voices.written_proportional_prefixes`, `voices.written_section_modal_endpoints`
- Détecteurs : score_counterpoint_context, score_entry_context v1 · Analyses citées : `analysis/examples/combined-rewrites-execution.md`, `analysis/examples/ornament-episodes-execution.md`

### `r49_familles_motif_variations` (motif_cellule_transformations) — familles autonomes de motifs, variations éparses, processus cyclique et retours mesurés
- Concepts (7) : `motif.autonomous_families`, `motif.family_variation_bridges`, `motif.sparse_family_variants`, `motif.free_extent_alternatives`, `motif.reduction_alternatives`, `motif.cyclic_process`, `motif.measured_block_returns`
- Détecteurs : motif_development_context, motif_family_context, motif_metric_context v1 · Analyses citées : `analysis/examples/adjacent-cell-sequences.md`, `analysis/examples/anchor-preserving-figuration.md`

### `r49_figuration_entrees_accompagnement` (motif_cellule_transformations) — figuration à ancre préservée, couverture d'entrées et accompagnement récurrent
- Concepts (4) : `motif.anchor_preserving_figuration`, `motif.reference_entry_coverage`, `motif.opening_extent_alternatives`, `motif.recurring_entry_accompaniment`
- Détecteurs : formal_context v1 · Analyses citées : `analysis/examples/adjacent-cell-sequences.md`

### `r49_transformations_notees_partition` (motif_cellule_transformations) — transformations de motifs notées en partition (axes, réseaux, réécritures)
- Concepts (11) : `motif.notated_family_axes`, `motif.notated_family_variation_bridges`, `motif.notated_sparse_family_variants`, `motif.notated_transformation_network`, `motif.notated_direct_pitch_transposition`, `motif.notated_piecewise_transformations`, `motif.notated_ordered_rewriting`, `motif.notated_free_extent_alternatives`, `motif.notated_combined_rewrites`, `motif.notated_segmented_rewrites`, `motif.notated_reduction_alternatives`
- Détecteurs : score_motif_context v1 · Analyses citées : `analysis/examples/combined-rewrites-execution.md`, `analysis/examples/imitative-answers-closure.md`

### `r49_entrees_arrivees_partition` (section_forme_region_tonale) — variantes d'entrées, gabarits de réponses et arrivées notées (partition)
- Concepts (8) : `motif.notated_entry_variants`, `motif.explicit_notated_response_templates`, `motif.notated_endpoint_variants`, `motif.notated_thematic_variants`, `motif.notated_fragment_lineage`, `motif.notated_formal_extent_context`, `form.notated_entry_architecture`, `form.notated_arrival_context`
- Détecteurs : score_entry_context v1 · Analyses citées : `analysis/examples/combined-rewrites-execution.md`

### `r49_profils_contrastes_roles` (section_forme_region_tonale) — profils indépendants, entrées de couches déplacées et combinaisons de rôles de phrase
- Concepts (3) : `form.independent_profile_contrasts`, `form.displaced_layer_entry`, `form.phrase_role_combination`
- Détecteurs : formal_context v1 · Analyses citées : `analysis/examples/adjacent-cell-sequences.md`

### `r49_continuite_registres_harmoniques` (section_forme_region_tonale) — continuité des registres harmoniques, y compris écrite
- Concepts (2) : `form.harmonic_register_continuity`, `form.written_harmonic_register_continuity`
- Détecteurs : score_notation_context, tonal_continuation v1 · Analyses citées : `analysis/examples/adjacent-cell-sequences.md`, `analysis/examples/composite-harmony-execution.md`

### `r49_reduction_harmonique_ecrite` (oeuvre_trajectoire) — réduction métrique harmonique écrite (partition)
- Concepts (1) : `form.written_harmonic_reduction_metric`
- Détecteurs : score_notation_context v1 · Analyses citées : `analysis/examples/composite-harmony-execution.md`

### `r49_continuation_retour_contextuels` (oeuvre_trajectoire) — continuation relationnelle et retour harmonique en contexte
- Concepts (2) : `memory.relational_continuation`, `form.harmonic_return_context`
- Détecteurs : contrapuntal_context, relational_memory_context v1 · Analyses citées : `analysis/examples/contextual-continuation-execution.md`

### `r49_notation_alignement_partition` (evenement_note) — hauteur de concert écrite, disposition non pitchée et alignement exact partition/MIDI
- Concepts (3) : `notation.written_concert_pitch`, `notation.unpitched_part_layout`, `notation.exact_score_midi_alignment`
- Détecteurs : score_notation_context v1 · Analyses citées : `analysis/examples/composite-harmony-execution.md`

### `r49_metrique_hierarchie_groupement` (temps_pulsion_groupement) — hiérarchie métrique, changement de groupement et pulsations concurrentes
- Concepts (7) : `rhythm.metric_hierarchy`, `rhythm.metric_grouping_change`, `rhythm.encoded_grouping`, `rhythm.grid_residual`, `rhythm.competing_pulse_levels`, `rhythm.contextual_pulse_evidence`, `rhythm.cross_boundary_cycle`
- Détecteurs : pulse_context, rhythmic_context v1 · Analyses citées : `analysis/examples/compact-report-metrics.md`

### `r49_rythme_periodes_subdivisions` (temps_pulsion_groupement) — périodes de mesure, subdivisions alternatives et projections temporelles
- Concepts (5) : `rhythm.measure_period_recurrence`, `rhythm.two_measure_timeline`, `rhythm.subdivision_alternatives`, `rhythm.reference_projection`, `rhythm.interlayer_timing`
- Détecteurs : rhythmic_context v1 · Analyses citées : `analysis/examples/compact-report-metrics.md`

### `r49_rythme_profils_contrastes` (temps_pulsion_groupement) — profils de timing joués, préparations et contrastes d'espacement/d'attaque
- Concepts (4) : `rhythm.performance_timing_profile`, `rhythm.preparation_contrast`, `rhythm.local_spacing_contrast`, `rhythm.attack_rate_contrast`
- Détecteurs : rhythmic_context v1 · Analyses citées : `analysis/examples/compact-report-metrics.md`

### `r49_texture_geometrie_reorchestration` (texture_couches) — géométrie des couches registrales, matériau réorchestré et conservation harmonique active
- Concepts (3) : `orchestration.registral_layer_geometry`, `orchestration.reorchestrated_material`, `orchestration.active_harmonic_conservation`
- Détecteurs : orchestral_texture_context v1 · Analyses citées : `analysis/examples/texture-geometry-execution.md`

### `r49_echanges_orchestraux_reciprocite` (texture_couches) — échanges réciproques et ancres de registre entre couches (alternances prouvées)
- Concepts (2) : `orchestration.reciprocal_exchange`, `orchestration.register_anchor_exchange`
- Détecteurs : formal_context v1 · Analyses citées : `analysis/examples/adjacent-cell-sequences.md`

### `r49_percussion_dispositions` (texture_couches) — dispositions d'attaques de percussion, réallocations et contrastes de gate/clés nominales
- Concepts (4) : `percussion.attack_layout`, `percussion.source_reallocation`, `percussion.nominal_key_contrast`, `percussion.gate_contrast`
- Détecteurs : percussion_context v1 · Analyses citées : `analysis/validation/r14_r15_native.py`

### `r49_performance_installation_declaree` (texture_couches) — budget d'action et transitions déclarés d'installation de performance
- Concepts (2) : `performance.declared_action_budget`, `performance.declared_transition`
- Détecteurs : performance_setup_context v1 · Analyses citées : `analysis/examples/structural-rhythm-execution.md`

## Relations

- Total : 30 (25 prouvées citées, 5 hypothèse_a_verifier).
- Ajoutées r49 prouvées (12, evidence_ref concordante avec la preuve r49 du concept) :
  - `rel_r49_contenance_oeuvre_continuation` contenance/imbrication : `oeuvre_reduction_trajectoire` → `r49_continuation_retour_contextuels` (concept `memory.relational_continuation`, analysis/examples/contextual-continuation-execution.md:3)
  - `rel_r49_contenance_section_profils` contenance/imbrication : `section_forme_retours_contrastes` → `r49_profils_contrastes_roles` (concept `form.phrase_role_combination`, analysis/examples/adjacent-cell-sequences.md:3)
  - `rel_r49_contenance_oeuvre_reduction_ecrite` contenance/imbrication : `oeuvre_reduction_trajectoire` → `r49_reduction_harmonique_ecrite` (concept `form.written_harmonic_reduction_metric`, analysis/examples/composite-harmony-execution.md:9)
  - `rel_r49_superposition_texture_echanges` superposition/vertical : `texture_couches_synchrones` → `r49_echanges_orchestraux_reciprocite` (concept `orchestration.reciprocal_exchange`, analysis/examples/adjacent-cell-sequences.md:3)
  - `rel_r49_superposition_collections_symetries` superposition/vertical : `r49_collections_hauteurs_regions` → `r49_symetries_destinations_chromatiques` (concept `harmony.augmented_symmetry`, analysis/examples/adjacent-cell-sequences.md:17)
  - `rel_r49_superposition_grille_metrique` superposition/vertical : `grille_notation_metrique` → `r49_metrique_hierarchie_groupement` (concept `rhythm.metric_grouping_change`, analysis/examples/compact-report-metrics.md:36)
  - `rel_r49_superposition_percussion_metrique` superposition/vertical : `r49_percussion_dispositions` → `r49_metrique_hierarchie_groupement` (concept `rhythm.competing_pulse_levels`, analysis/examples/compact-report-metrics.md:36)
  - `rel_r49_sequence_metrique_periodes` sequence/horizontal : `r49_metrique_hierarchie_groupement` → `r49_rythme_periodes_subdivisions` (concept `rhythm.measure_period_recurrence`, analysis/examples/compact-report-metrics.md:36)
  - `rel_r49_transformation_familles_notees` transformation/horizontal : `r49_familles_motif_variations` → `r49_transformations_notees_partition` (concept `motif.notated_transformation_network`, analysis/examples/imitative-answers-closure.md:1)
  - `rel_r49_reprise_motif_familles` reprise_variation/horizontal : `motif_reprise_exacte` → `r49_familles_motif_variations` (concept `motif.measured_block_returns`, analysis/examples/anchor-preserving-figuration.md:3)
  - `rel_r49_sequence_jazz_guides_etendues` sequence/horizontal : `r49_jazz_guides_substitutions_cycles` → `r49_jazz_sonorites_etendues` (concept `harmony.extended_dominant_path`, analysis/examples/altered-dominant-execution.md:3)
  - `rel_r49_contenance_cadence_substitutions` contenance/imbrication : `cadence_schema_arrivee` → `r49_substitutions_preparations_tonales` (concept `harmony.deceptive_mode_arrival`, analysis/examples/aug6-witnesses-execution.md:23)

## Points de contact horizontal↔vertical

- Total : 10 prouvés cités, dont 4 ajoutés r49 :
  - point de contact métrique moderne (changement de groupement) → `r49_metrique_hierarchie_groupement` (analysis/examples/compact-report-metrics.md:36)
  - entrée de couche déplacée (contact forme/couches) → `r49_profils_contrastes_roles` (analysis/examples/adjacent-cell-sequences.md:3)
  - ancre de registre en échange orchestral (contact horizontal/vertical) → `r49_echanges_orchestraux_reciprocite` (analysis/examples/adjacent-cell-sequences.md:3)
  - arrivées de guides jazz (contact vertical/harmonique) → `r49_jazz_guides_substitutions_cycles` (analysis/examples/altered-dominant-execution.md:3)

## Hypothèses nommées non promues (lacunes r49, aucun concept inventé)

- `hyp_structures_chanson_actuelle` — structures de chanson actuelle (intro/couplet/refrain/bridge nommés) : Aucun concept_id intro/couplet/refrain/bridge dans les 236 concepts r49 : rôle nommé non prouvé, jamais promu. Les équivalents génériques form.* ne prouvent pas ces rôles.
- `hyp_roles_solo_nommes` — rôles solistes nommés (solo) : Aucun concept solo dans les 236 concepts r49. Les alternances prouvées sont orchestration.reciprocal_exchange / register_anchor_exchange (unité r49_echanges_orchestraux_reciprocite), sans rôle soliste nommé.

Les 16 concepts nouveaux de couverture (film/jazz/piano/guitare/electroacoustique/vocal) sont tous
`sans_preuve` avec décision (d) au registre r49 ; ils ne sont dans aucune unité. Les structures
intro/couplet/refrain/bridge et le rôle soliste nommé n'ont aucun concept_id dans les 236 :
lacunes nommées ci-dessus, détecteur nouveau requis (gel r43), jamais promues sur intuition.

## Garde-fous

```bash
timeout 300 python3 analysis/validation/r49_vocabulary_guard.py
timeout 300 python3 analysis/validation/r47_vocabulary_guard.py
timeout 300 python3 analysis/validation/r48_promotion_guard.py
```
Contre-cas : `--countercase` sur les trois gardes (rouge nommé exigé).
