# Langage de composition — hiérarchie horizontal/vertical et vocabulaire exécutable (chantier 47, r47)

Registre machine : `analysis/knowledge/composition_vocabulary.json` (`anamu.composition-vocabulary/2`, chargeur acceptant `/1` et `/2`), consommé par `analysis/anamu/composition_plan.py` via `select_vocabulary_units` (refus nommé hors sélection prouvée). Source unique : l'inventaire r47 `analysis/knowledge/composition_inventory.json` (188 prouvés / 21 `declare_seul` / 11 `sans_preuve` ; 41 détecteurs v1). Aucune nouvelle analyse ad hoc ; les preuves citées sont des rapports d'exécution déjà produits (convergence H29, hiérarchies/réductions H26, U.S.H. H32, installation/pivotement H35, six-quatre H07, cadences/contunuations, contrepoint et rythmes attestés). Depuis r48 (`r48-promotion-164-decisions`), chaque concept du catalogue de 164 a une décision nommée au registre `analysis/knowledge/composition_promotion_decisions.json` ; une seule promotion sur double preuve a été appliquée (`centre_modal_appui_grave`), voir ci-dessous. Le catalogue restant est nommé comme tel : jamais présenté comme langage branché.

## Niveaux admis (opérateur existant obligatoire)

- **evenement_note** (événement / note) — opérateurs : event_inventory, notated_timing, pitch_collection_context, pitch_paired_context ; concepts prouvés : notation.key_events, rhythm.notated_grid, pitch.support_attacks, pitch.support_duration.
- **sonorite_voicing** (sonorité / voicing) — opérateurs : jazz_voicing_context, pitch_paired_context, sonority_candidates ; concepts prouvés : harmony.sonority, harmony.lowest_pitch, harmony.registered_voicing, texture.exact_voicing_reallocation, pitch.vertical_collection.
- **accord_fonction_en_contexte** (accord / fonction en contexte) — opérateurs : contextual_six_four, contrapuntal_context, jazz_voicing_context, score_notation_context, tonal_context, tonal_continuation ; concepts prouvés : harmony.functional_unit_candidate, harmony.predominant_path, harmony.six_four_context, harmony.dominant_continuation, harmony.notated_six_four_context, harmony.persistent_bass_support.
- **ligne_melodie_tons_etrangers** (ligne / mélodie et tons étrangers) — opérateurs : chromatic_context, contrapuntal_context, cross_line_melodic, pitch_collection_context, tonal_context ; concepts prouvés : voices.pair_motion_geometry, voices.aligned_note_against_note, voices.independence, motif.cross_line_transformation, pitch.scale_membership, harmony.chromatic_elaboration_context, harmony.diminished_context, harmony.augmented_sixth_variants.
- **motif_cellule_transformations** (motif / cellule et transformations) — opérateurs : exact_recurrence, formal_context, motif_development_context, motif_direct_transposition_context, motif_family_context ; concepts prouvés : motif.adjacent_cell_sequence, motif.exact_recurrence, motif.internal_alignment, motif.prefix_variation, motif.direct_pitch_transposition, motif.ordered_rewriting, motif.piecewise_transformations, motif.transformation_network, motif.combined_rewrites, motif.segmented_rewrites.
- **phrase_unite_fonctionnelle_cadence** (phrase / unité fonctionnelle et cadence) — opérateurs : cadential_context, jazz_voicing_context, memory_context, tonal_continuation ; concepts prouvés : form.harmonic_phrase_hierarchy, memory.harmonic_expectation_interaction, harmony.cadential_arrival_shape, form.cadential_trajectory, harmony.terminal_dominant_direction, harmony.cadential_anchor_alignment.
- **section_forme_region_tonale** (section / forme et région tonale) — opérateurs : formal_context, pitch_collection_context, pitch_paired_context, tonal_context, tonal_continuation ; concepts prouvés : form.attack_block_order, form.independent_returns, form.contrasting_continuations, pitch.collection_regions_duration, pitch.collection_regions_attacks, harmony.tonal_installation_evidence, harmony.diatonic_pivot, harmony.tonicization, harmony.modulation.
- **oeuvre_trajectoire** (œuvre / trajectoire) — opérateurs : contrapuntal_context, memory_context, relational_memory_context, score_notation_context, tonal_continuation ; concepts prouvés : memory.within_work_continuation, memory.contextual_continuation, form.harmonic_reduction_metric, form.written_harmonic_phrase_hierarchy, form.local_linear_reduction.
- **texture_couches** (texture / couches (transversal, admis car opérateurs prouvés)) — opérateurs : contrapuntal_context, orchestral_texture_context, pulse_context ; concepts prouvés : orchestration.active_texture_density, orchestration.synchronized_layer_relation, orchestration.layer_inventory_transition, voices.polyphonic_rhythmic_roles, rhythm.layer_pulse_relation.

## Unités prouvées (sélectionnables)

### evenement_attaque_duree — événement d'attaque et durée portée [evenement_note]
- Concepts prouvés : notation.key_events, pitch.support_attacks, pitch.support_duration.
- Conditions d'emploi : attaque/durée encodées dans l'entrée MIDI ou notée.
- Combinatoire horizontale : ['durées portées et attaques ordonnées dans la ligne'].
- Combinatoire verticale : ['touches coattaquées lues comme support vertical de la date (pitch.support_attacks)'].
- Transformations attestées : portée de durée observée (pitch.support_duration).
- Incompatibilités prouvées : aucune publiée dans l'inventaire pour cette unité (champ publié vide)..
- Preuves : notation.key_events via `event_inventory` v1 (analysis/examples/harmony.md:27) ; pitch.support_attacks via `pitch_collection_context` v1 (analysis/examples/anchor-preserving-figuration.md:3) ; pitch.support_duration via `pitch_paired_context` v1 (analysis/examples/anchor-preserving-figuration.md:3).

### grille_notation_metrique — grille de notation et temps noté [evenement_note]
- Concepts prouvés : rhythm.notated_grid, notation.grouped_attack_positions.
- Conditions d'emploi : grille explicite dans la source (mesures/positions groupées).
- Combinatoire horizontale : ['positions groupées séquencées sur la grille'].
- Combinatoire verticale : ['attaques simultanées repérées par position groupée'].
- Transformations attestées : groupement des positions d'attaque (notation.grouped_attack_positions).
- Incompatibilités prouvées : aucune publiée dans l'inventaire pour cette unité (champ publié vide)..
- Preuves : rhythm.notated_grid via `notated_timing` v1 (analysis/examples/harmony.md:41) ; notation.grouped_attack_positions via `score_entry_context` v1 (analysis/examples/combined-rewrites-execution.md:15).

### sonorite_classes_hauteurs — sonorité en classes de hauteurs [sonorite_voicing]
- Concepts prouvés : harmony.sonority, pitch.vertical_collection.
- Conditions d'emploi : tranche/sonorité simultanée lisible dans l'entrée.
- Combinatoire horizontale : ['successions de sonorités (chaîne horizontale de tranches)'].
- Combinatoire verticale : ['collection verticale à la date, indépendamment de la fonction'].
- Transformations attestées : lecture en classes de hauteurs (harmony.sonority).
- Incompatibilités prouvées : aucune publiée dans l'inventaire pour cette unité (champ publié vide)..
- Preuves : harmony.sonority via `sonority_candidates` v1 (analysis/examples/adjacent-cell-sequences.md:17) ; pitch.vertical_collection via `pitch_paired_context` v1 (analysis/examples/anchor-preserving-figuration.md:3).

### voicing_position_grave — voicing et position grave / renversement candidat [sonorite_voicing]
- Concepts prouvés : harmony.lowest_pitch, harmony.registered_voicing.
- Conditions d'emploi : sonorité avec grave identifiable.
- Combinatoire horizontale : ["voicing repris d'une sonorité à l'autre par conservation des registres"].
- Combinatoire verticale : ['registre et grave déterminent le renversement candidat'].
- Transformations attestées : renversement candidat depuis la position grave (harmony.lowest_pitch).
- Incompatibilités prouvées : aucune publiée dans l'inventaire pour cette unité (champ publié vide)..
- Preuves : harmony.lowest_pitch via `sonority_candidates` v1 (analysis/examples/adjacent-cell-sequences.md:17) ; harmony.registered_voicing via `jazz_voicing_context` v1 (analysis/examples/altered-dominant-execution.md:3).

### voicing_reallocation_exacte — réallocation exacte de voicing [sonorite_voicing]
- Concepts prouvés : texture.exact_voicing_reallocation.
- Conditions d'emploi : même collection, autre répartition entre voix/instruments.
- Combinatoire horizontale : ['réallocation enchaînée dans la succession'].
- Combinatoire verticale : ['mêmes classes, autre distribution verticale'].
- Transformations attestées : réallocation exacte attestée (texture.exact_voicing_reallocation).
- Incompatibilités prouvées : aucune publiée dans l'inventaire pour cette unité (champ publié vide)..
- Preuves : texture.exact_voicing_reallocation via `jazz_voicing_context` v1 (analysis/examples/altered-dominant-execution.md:3).

### accord_fonction_en_contexte — accord/fonction en contexte (unité fonctionnelle candidate) [accord_fonction_en_contexte]
- Concepts prouvés : harmony.functional_unit_candidate.
- Conditions d'emploi : contexte tonal/jazz présent dans l'entrée ; candidat, jamais fonction unique déduite d'une collection seule.
- Combinatoire horizontale : ['unités enchaînées par continuations dominantes/prédominantes'].
- Combinatoire verticale : ['accord lu dans son contexte vertical et temporel'].
- Transformations attestées : promotion d'unité fonctionnelle candidate (harmony.functional_unit_candidate).
- Incompatibilités prouvées : Une collection seule ne suffit pas à déduire une fonction unique (conservée candidate). (analysis/examples/ush-segmentation-execution.md:7).
- Preuves : harmony.functional_unit_candidate via `jazz_voicing_context` v1 (analysis/examples/altered-dominant-execution.md:3).

### schema_predominant_dominante — schéma prédominant → dominante [accord_fonction_en_contexte]
- Concepts prouvés : harmony.predominant_path, harmony.dominant_continuation.
- Conditions d'emploi : cadre tonal avec dominante identifiable ou préparation prédominante.
- Combinatoire horizontale : ['prédominante puis dominante en séquence'].
- Combinatoire verticale : ['préparation verticale de la dominante'].
- Transformations attestées : chemin prédominant (harmony.predominant_path); continuation dominante (harmony.dominant_continuation).
- Incompatibilités prouvées : Arrivée déceptive sans mode tonique compatible : aucune frontière authentique créée. (analysis/examples/harmonic-phrase-hierarchy-execution.md:7).
- Preuves : harmony.predominant_path via `tonal_context` v1 (analysis/examples/aug6-witnesses-execution.md:23) ; harmony.dominant_continuation via `tonal_continuation` v1 (analysis/examples/adjacent-cell-sequences.md:3).

### six_four_contextuel — six-quatre contextuel (lectures concurrentes) [accord_fonction_en_contexte]
- Concepts prouvés : harmony.six_four_context, harmony.notated_six_four_context, harmony.persistent_bass_support.
- Conditions d'emploi : figure triadique 6/4 exacte sur tranches actives ; lectures concurrentes conservées.
- Combinatoire horizontale : ['résolution simultanée ou décalée vers la cible'].
- Combinatoire verticale : ['basse persistante ou grave déplacé selon la lecture'].
- Transformations attestées : résolution contextuelle du six-quatre (harmony.six_four_context).
- Incompatibilités prouvées : Les lectures cadence/passage/pédale/arpégiation restent concurrentes et non exclusives. (analysis/examples/six-four-closure-execution.md:7).
- Preuves : harmony.six_four_context via `contextual_six_four` v1 (analysis/examples/anchor-preserving-figuration.md:3) ; harmony.notated_six_four_context via `score_notation_context` v1 (analysis/examples/composite-harmony-execution.md:9) ; harmony.persistent_bass_support via `contrapuntal_context` v1 (analysis/examples/contextual-continuation-execution.md:3).

### paire_contrepoint_note_contre_note — paire de voix, note contre note, indépendance [ligne_melodie_tons_etrangers]
- Concepts prouvés : voices.aligned_note_against_note, voices.independence, voices.pair_motion_geometry.
- Conditions d'emploi : deux lignes avec attaques alignées ou comparables.
- Combinatoire horizontale : ['mouvement de paire dans le temps'].
- Combinatoire verticale : ['intervalle vertical entre les deux lignes à chaque attaque commune'].
- Transformations attestées : géométrie de mouvement de paire (voices.pair_motion_geometry).
- Incompatibilités prouvées : aucune publiée dans l'inventaire pour cette unité (champ publié vide)..
- Preuves : voices.aligned_note_against_note via `contrapuntal_context` v1 (analysis/examples/contextual-continuation-execution.md:3) ; voices.independence via `contrapuntal_context` v1 (analysis/examples/contextual-continuation-execution.md:3) ; voices.pair_motion_geometry via `contrapuntal_context` v1 (analysis/examples/contextual-continuation-execution.md:3).

### ligne_tons_etrangers — ligne mélodique et tons étrangers en contexte [ligne_melodie_tons_etrangers]
- Concepts prouvés : pitch.scale_membership, harmony.chromatic_elaboration_context, harmony.diminished_context, harmony.augmented_sixth_variants, motif.cross_line_transformation.
- Conditions d'emploi : collection de référence ou contexte chromatique présent.
- Combinatoire horizontale : ['tons étrangers traversent la ligne ou migrent entre lignes'].
- Combinatoire verticale : ['note étrangère lue contre la sonorité verticale simultanée'].
- Transformations attestées : élaboration chromatique en contexte (harmony.chromatic_elaboration_context); transformation mélodique inter-lignes (motif.cross_line_transformation).
- Incompatibilités prouvées : aucune publiée dans l'inventaire pour cette unité (champ publié vide)..
- Preuves : pitch.scale_membership via `pitch_collection_context` v1 (analysis/examples/anchor-preserving-figuration.md:3) ; harmony.chromatic_elaboration_context via `chromatic_context` v1 (analysis/examples/adjacent-cell-sequences.md:3) ; harmony.diminished_context via `chromatic_context` v1 (analysis/examples/adjacent-cell-sequences.md:3) ; harmony.augmented_sixth_variants via `tonal_context` v1 (analysis/examples/aug6-witnesses-execution.md:23) ; motif.cross_line_transformation via `cross_line_melodic` v1 (analysis/examples/autonomous-motif-families-execution.md:21).

### motif_cellule_adjacente — cellule adjacente et alignement interne [motif_cellule_transformations]
- Concepts prouvés : motif.adjacent_cell_sequence, motif.internal_alignment.
- Conditions d'emploi : cellule détectée avec alignement interne mesurable.
- Combinatoire horizontale : ['cellules adjacentes en séquence'].
- Combinatoire verticale : ['cellule superposée à une autre ligne/sonorité'].
- Transformations attestées : séquence de cellules adjacentes (motif.adjacent_cell_sequence).
- Incompatibilités prouvées : aucune publiée dans l'inventaire pour cette unité (champ publié vide)..
- Preuves : motif.adjacent_cell_sequence via `formal_context` v1 (analysis/examples/adjacent-cell-sequences.md:3) ; motif.internal_alignment via `motif_development_context` v1 (analysis/examples/anchor-preserving-figuration.md:3).

### motif_reprise_exacte — motif : reprise exacte / récurrence maximale [motif_cellule_transformations]
- Concepts prouvés : motif.exact_recurrence.
- Conditions d'emploi : récurrence littérale dans l'entrée.
- Combinatoire horizontale : ['reprise à date ultérieure de la même cellule'].
- Combinatoire verticale : ['reprise contre nouvelle sonorité verticale'].
- Transformations attestées : récurrence exacte (motif.exact_recurrence).
- Incompatibilités prouvées : aucune publiée dans l'inventaire pour cette unité (champ publié vide)..
- Preuves : motif.exact_recurrence via `exact_recurrence` v1 (analysis/examples/compact-report-metrics.md:184).

### motif_transformation_ordonnee — motif : transformations ordonnées, directes et par morceaux [motif_cellule_transformations]
- Concepts prouvés : motif.direct_pitch_transposition, motif.ordered_rewriting, motif.piecewise_transformations, motif.prefix_variation.
- Conditions d'emploi : motif source identifié ; transformation bornée à celles attestées.
- Combinatoire horizontale : ['transposition directe, réécriture ordonnée, variation de préfixe en séquence'].
- Combinatoire verticale : ['transformation appliquée sous contrainte de la verticalité présente'].
- Transformations attestées : transposition directe de hauteur (motif.direct_pitch_transposition); réécriture ordonnée (motif.ordered_rewriting); variation de préfixe (motif.prefix_variation).
- Incompatibilités prouvées : aucune publiée dans l'inventaire pour cette unité (champ publié vide)..
- Preuves : motif.direct_pitch_transposition via `motif_direct_transposition_context` v1 (analysis/examples/direct-transposition-closure.md:7) ; motif.ordered_rewriting via `motif_family_context` v1 (analysis/examples/adjacent-cell-sequences.md:3) ; motif.piecewise_transformations via `motif_family_context` v1 (analysis/examples/adjacent-cell-sequences.md:3) ; motif.prefix_variation via `motif_development_context` v1 (analysis/examples/anchor-preserving-figuration.md:3).

### motif_reseau_transformations — motif : réseau et réécritures combinées/segmentées [motif_cellule_transformations]
- Concepts prouvés : motif.transformation_network, motif.combined_rewrites, motif.segmented_rewrites.
- Conditions d'emploi : plusieurs variantes attestées reliées en réseau.
- Combinatoire horizontale : ['combinaisons et segments réécrits enchaînés'].
- Combinatoire verticale : ['variantes confrontées à la même verticalité'].
- Transformations attestées : réseau de transformations (motif.transformation_network); réécritures segmentées (motif.segmented_rewrites).
- Incompatibilités prouvées : aucune publiée dans l'inventaire pour cette unité (champ publié vide)..
- Preuves : motif.transformation_network via `motif_family_context` v1 (analysis/examples/adjacent-cell-sequences.md:3) ; motif.combined_rewrites via `motif_family_context` v1 (analysis/examples/adjacent-cell-sequences.md:3) ; motif.segmented_rewrites via `motif_family_context` v1 (analysis/examples/adjacent-cell-sequences.md:3).

### phrase_hierarchie_harmonique — hiérarchie harmonique de phrase (partitions concurrentes) [phrase_unite_fonctionnelle_cadence]
- Concepts prouvés : form.harmonic_phrase_hierarchy.
- Conditions d'emploi : arrivées candidates et coupes candidates présentes ; partitions alternatives conservées.
- Combinatoire horizontale : ['unités ordonnées par coupes candidates successives'].
- Combinatoire verticale : ['arrivées intérieures contenues ou traversant les coupes'].
- Transformations attestées : raffinement strict entre partitions (form.harmonic_phrase_hierarchy).
- Incompatibilités prouvées : Le raffinement exige l'inclusion de toutes les coupes ; sinon les partitions restent concurrentes/non emboîtées. (analysis/examples/harmonic-phrase-hierarchy-execution.md:7).
- Preuves : form.harmonic_phrase_hierarchy via `tonal_continuation` v1 (analysis/examples/harmonic-phrase-hierarchy-execution.md:11).

### cadence_schema_arrivee — schéma de cadence / forme d'arrivée [phrase_unite_fonctionnelle_cadence]
- Concepts prouvés : harmony.cadential_arrival_shape, form.cadential_trajectory, harmony.terminal_dominant_direction, harmony.cadential_anchor_alignment.
- Conditions d'emploi : appui dominant et cible d'arrivée observables ; pont cadentiel sous conditions du noyau.
- Combinatoire horizontale : ["trajectoire cadentielle orientée vers l'arrivée"].
- Combinatoire verticale : ["alignement d'ancre cadentielle sur la verticale d'arrivée"].
- Transformations attestées : forme d'arrivée cadentielle (harmony.cadential_arrival_shape); trajectoire cadentielle (form.cadential_trajectory).
- Incompatibilités prouvées : Promotion racine-tierce seulement sous concordance du pont cadentiel natif (H29). (analysis/examples/harmonic-convergence-native-execution.md:33).
- Preuves : harmony.cadential_arrival_shape via `cadential_context` v1 (analysis/examples/adjacent-cell-sequences.md:3) ; form.cadential_trajectory via `cadential_context` v1 (analysis/examples/adjacent-cell-sequences.md:3) ; harmony.terminal_dominant_direction via `cadential_context` v1 (analysis/examples/adjacent-cell-sequences.md:3) ; harmony.cadential_anchor_alignment via `jazz_voicing_context` v1 (analysis/examples/altered-dominant-execution.md:3).

### texture_couches_synchrones — texture : couches synchronisées et densité active [texture_couches]
- Concepts prouvés : orchestration.active_texture_density, orchestration.synchronized_layer_relation, orchestration.layer_inventory_transition, voices.polyphonic_rhythmic_roles, rhythm.layer_pulse_relation.
- Conditions d'emploi : plusieurs couches/instruments identifiables.
- Combinatoire horizontale : ["transition d'inventaire de couches dans le temps"].
- Combinatoire verticale : ['couches superposées et rôles rythmiques polyphoniques'].
- Transformations attestées : relation de couches synchronisées (orchestration.synchronized_layer_relation).
- Incompatibilités prouvées : aucune publiée dans l'inventaire pour cette unité (champ publié vide)..
- Preuves : orchestration.active_texture_density via `orchestral_texture_context` v1 (analysis/examples/reorchestration-material-execution.md:7) ; orchestration.synchronized_layer_relation via `orchestral_texture_context` v1 (analysis/examples/reorchestration-material-execution.md:7) ; orchestration.layer_inventory_transition via `orchestral_texture_context` v1 (analysis/examples/reorchestration-material-execution.md:7) ; voices.polyphonic_rhythmic_roles via `contrapuntal_context` v1 (analysis/examples/contextual-continuation-execution.md:3) ; rhythm.layer_pulse_relation via `pulse_context` v1 (analysis/examples/compact-report-metrics.md:359).

### section_forme_retours_contrastes — section/forme : ordre de blocs, retours indépendants, continuations contrastées [section_forme_region_tonale]
- Concepts prouvés : form.attack_block_order, form.independent_returns, form.contrasting_continuations.
- Conditions d'emploi : blocs/sections observables dans l'entrée.
- Combinatoire horizontale : ['ordre de blocs, retours et continuations contrastées en séquence'].
- Combinatoire verticale : ['sections superposées comme retours contre contexte présent'].
- Transformations attestées : retours indépendants (form.independent_returns); continuations contrastées (form.contrasting_continuations).
- Incompatibilités prouvées : aucune publiée dans l'inventaire pour cette unité (champ publié vide)..
- Preuves : form.attack_block_order via `formal_context` v1 (analysis/examples/adjacent-cell-sequences.md:3) ; form.independent_returns via `formal_context` v1 (analysis/examples/adjacent-cell-sequences.md:3) ; form.contrasting_continuations via `formal_context` v1 (analysis/examples/adjacent-cell-sequences.md:3).

### region_tonale_installation_pivot — région tonale : installation, pivot diatonique, tonicisation/modulation [section_forme_region_tonale]
- Concepts prouvés : harmony.tonal_installation_evidence, harmony.diatonic_pivot, harmony.tonicization, harmony.modulation.
- Conditions d'emploi : centre/région ancrés ; niveau d'installation seulement si continuation observée.
- Combinatoire horizontale : ['pivot puis installation/prolongation de la région'].
- Combinatoire verticale : ['centre installé lu contre les sonorités de la région'].
- Transformations attestées : pivot diatonique (harmony.diatonic_pivot); tonicisation (harmony.tonicization).
- Incompatibilités prouvées : Faute de preuve de continuation, le niveau reste not_established et ne doit pas être promu zone installée. (analysis/examples/h35-installation-levels-execution.md:12).
- Preuves : harmony.tonal_installation_evidence via `tonal_context` v1 (analysis/examples/aug6-witnesses-execution.md:23) ; harmony.diatonic_pivot via `tonal_context` v1 (analysis/examples/aug6-witnesses-execution.md:23) ; harmony.tonicization via `tonal_continuation` v1 (analysis/examples/adjacent-cell-sequences.md:3) ; harmony.modulation via `tonal_continuation` v1 (analysis/examples/adjacent-cell-sequences.md:3).

### oeuvre_reduction_trajectoire — œuvre : réduction, mémoire et trajectoire [oeuvre_trajectoire]
- Concepts prouvés : memory.within_work_continuation, memory.contextual_continuation, form.harmonic_reduction_metric, form.written_harmonic_phrase_hierarchy, form.local_linear_reduction.
- Conditions d'emploi : œuvre/entrée complète avec continuations et réductions candidates.
- Combinatoire horizontale : ["continuation dans l'œuvre et réduction métrique en séquence"].
- Combinatoire verticale : ['réductions locales superposées aux appuis globaux'].
- Transformations attestées : continuation dans l'œuvre (memory.within_work_continuation); réduction linéaire locale (form.local_linear_reduction).
- Incompatibilités prouvées : Sur BWV 846 (H32), la lecture coattaque stricte donne 1 ancre, 0 unité, 0 partition : incompatibilité de cette lecture avec l'unité fonctionnelle sur cette pièce. (analysis/examples/bwv846-ush-execution.md:58).
- Preuves : memory.within_work_continuation via `memory_context` v1 (analysis/examples/harmonic-convergence-native-execution.md:5) ; memory.contextual_continuation via `relational_memory_context` v1 (analysis/examples/contextual-continuation-execution.md:3) ; form.harmonic_reduction_metric via `tonal_continuation` v1 (analysis/examples/adjacent-cell-sequences.md:3) ; form.written_harmonic_phrase_hierarchy via `score_notation_context` v1 (analysis/examples/composite-harmony-execution.md:9) ; form.local_linear_reduction via `contrapuntal_context` v1 (analysis/examples/contextual-continuation-execution.md:3).

### centre_modal_appui_grave — centre modal sous appui grave récurrent, confronté à l’arrivée cadentielle [phrase_unite_fonctionnelle_cadence] (promotion r48, double preuve)
- Concepts prouvés : harmony.modal_bass_center.
- Conditions d'emploi : appui grave récurrent observé sur le span (modal_bass_context) ; rotations diatoniques conditionnées au grave, aucun centre élu sans appui cadentiel conjoint.
- Combinatoire horizontale : rotations modales du span d'appui grave confrontées, sur le même span, aux formes d'arrivée cadentielle et arêtes dominantes (h38).
- Combinatoire verticale : centre modal conditionné au grave lu contre l'arrivée cadentielle du même span temporel (confrontation).
- Transformations attestées : confrontation modal_bass_cadential_confrontation.
- Incompatibilités prouvées : aucune publiée dans l'inventaire pour cette unité (champ publié vide).
- Preuves : harmony.modal_bass_center via `tonal_context` v1 (analysis/examples/h38-cadence-confrontation-execution.md:14) — ligne relue : le joint `modal_bass_cadential_confrontation` (`harmony.modal_bass_center + harmony.cadential_arrival_shape`) vers l'unité prouvée `cadence_schema_arrivee`. Relation `rel_confrontation_centre_modal_cadence` (confrontation/imbrication, prouve).

## Relations d'imbrication et horizontal/vertical

Chaque relation `prouve` cite une preuve d'inventaire ; toute autre porte `statut = hypothese_a_verifier` et n'est pas sélectionnable comme prouvée.

- `rel_contenance_phrase_accord` contenance/imbrication phrase_hierarchie_harmonique → accord_fonction_en_contexte — prouve, preuve analysis/examples/harmonic-phrase-hierarchy-execution.md:11 (concept form.harmonic_phrase_hierarchy).
- `rel_sequence_cellules` sequence/horizontal motif_cellule_adjacente → motif_reprise_exacte — prouve, preuve analysis/examples/adjacent-cell-sequences.md:3 (concept motif.adjacent_cell_sequence).
- `rel_superposition_sonorite_voicing` superposition/vertical sonorite_classes_hauteurs → voicing_position_grave — prouve, preuve analysis/examples/adjacent-cell-sequences.md:17 (concept harmony.sonority).
- `rel_transformation_motifs` transformation/horizontal motif_transformation_ordonnee → motif_reseau_transformations — prouve, preuve analysis/examples/adjacent-cell-sequences.md:3 (concept motif.transformation_network).
- `rel_reprise_section` reprise_variation/horizontal section_forme_retours_contrastes → motif_reprise_exacte — prouve, preuve analysis/examples/adjacent-cell-sequences.md:3 (concept form.independent_returns).
- `rel_contenance_oeuvre_phrase` contenance/imbrication oeuvre_reduction_trajectoire → phrase_hierarchie_harmonique — prouve, preuve analysis/examples/contextual-continuation-execution.md:3 (concept form.local_linear_reduction).
- `rel_sequence_pred_cadence` sequence/horizontal schema_predominant_dominante → cadence_schema_arrivee — prouve, preuve analysis/examples/adjacent-cell-sequences.md:3 (concept harmony.cadential_arrival_shape).
- `rel_superposition_texture` superposition/vertical texture_couches_synchrones → sonorite_classes_hauteurs — prouve, preuve analysis/examples/reorchestration-material-execution.md:7 (concept orchestration.synchronized_layer_relation).
- `rel_contact_evenement_sonorite` sequence/vertical evenement_attaque_duree → sonorite_classes_hauteurs — prouve, preuve analysis/examples/anchor-preserving-figuration.md:3 (concept pitch.support_attacks).
- `rel_transformation_ligne_motif` transformation/horizontal ligne_tons_etrangers → motif_transformation_ordonnee — prouve, preuve analysis/examples/autonomous-motif-families-execution.md:21 (concept motif.cross_line_transformation).
- `rel_hv_sixfour_accord` contenance/imbrication six_four_contextuel → accord_fonction_en_contexte — prouve, preuve analysis/examples/anchor-preserving-figuration.md:3 (concept harmony.six_four_context).
- `rel_region_phrase` contenance/imbrication region_tonale_installation_pivot → phrase_hierarchie_harmonique — prouve, preuve analysis/examples/aug6-witnesses-execution.md:23 (concept harmony.tonal_installation_evidence).
- `rel_hyp_fonction_globale` contenance/imbrication phrase_hierarchie_harmonique → hyp_fonction_cadence_globale — **hypothese_a_verifier** : harmony.function / harmony.cadence / form.phrase_hierarchy sont sans_preuve à l'inventaire : relation non sélectionnable comme prouvée.
- `rel_hyp_theme_identite` reprise_variation/horizontal motif_reprise_exacte → hyp_identite_thematique — **hypothese_a_verifier** : motif.thematic_identity est sans_preuve à l'inventaire.
- `rel_hyp_voicing_spectral` superposition/vertical texture_couches_synchrones → hyp_voicing_spectral — **hypothese_a_verifier** : orchestration.conditional_spectral_voicing est declare_seul et hors langage symbolique prouvé.
- `rel_confrontation_centre_modal_cadence` confrontation/imbrication centre_modal_appui_grave → cadence_schema_arrivee — prouve, preuve analysis/examples/h38-cadence-confrontation-execution.md:14 (concept harmony.modal_bass_center).

## Points de contact par niveau

- [phrase_unite_fonctionnelle_cadence] **cadence (arrivée cadentielle)** (unité `cadence_schema_arrivee`) — preuve analysis/examples/adjacent-cell-sequences.md:3.
- [phrase_unite_fonctionnelle_cadence] **ponctuation (coupe candidate de partition)** (unité `phrase_hierarchie_harmonique`) — preuve analysis/examples/harmonic-phrase-hierarchy-execution.md:11.
- [section_forme_region_tonale] **articulation formelle (frontière/retour de section)** (unité `section_forme_retours_contrastes`) — preuve analysis/examples/adjacent-cell-sequences.md:3.
- [accord_fonction_en_contexte] **articulation prédominant→dominante** (unité `schema_predominant_dominante`) — preuve analysis/examples/aug6-witnesses-execution.md:23.
- [evenement_note] **ponctuation métrique (position groupée)** (unité `grille_notation_metrique`) — preuve analysis/examples/combined-rewrites-execution.md:15.
- [oeuvre_trajectoire] **ponctuation globale (réduction métrique)** (unité `oeuvre_reduction_trajectoire`) — preuve analysis/examples/adjacent-cell-sequences.md:3.

## Hypothèses marquées (jamais prouvées)

- `hyp_fonction_cadence_globale` (fonction / cadence / hiérarchie de phrase globales) — Concepts sans_preuve à l'inventaire r47 : jamais sélectionnables comme prouvés. Concepts : harmony.function, harmony.cadence, form.phrase_hierarchy.
- `hyp_identite_thematique` (identité thématique du motif) — Concept sans_preuve à l'inventaire r47. Concepts : motif.thematic_identity.
- `hyp_voicing_spectral` (voicing spectral / audio) — Concepts declare_seul, voie spectrale/audio : hors langage MIDI symbolique prouvé, jamais promus ici. Concepts : orchestration.conditional_spectral_voicing, audio.spectral_distribution.

## Ce qui resterait catalogue sans combinatoire prouvée

Sur 188 concepts prouvés, 57 entrent dans au moins une unité ci-dessus (56 r47 + 1 promotion r48) ; les **163 autres concepts du catalogue de 164** ne sont pas promus en unités dans cette synthèse : sans relation d'imbrication ni combinatoire horizontale/verticale prouvée ici, ils restent un catalogue de concepts détectables, pas un vocabulaire composable. Liste complète au registre machine (`catalogue_sans_combinatoire_prouvee_dans_cette_synthese`, 163 entrées en `/2`) et décisions nommées une par concept au registre r48 `analysis/knowledge/composition_promotion_decisions.json` (164/164 : 1 promu sur double preuve, 129 conservés au catalogue sans combinatoire prouvée, 19 hors périmètre MIDI actuel, 13 conservés sans preuve, 2 redondants avec un concept promu nommé). Les 21 `declare_seul` et 11 `sans_preuve` (dont `harmony.function`, `harmony.cadence`, `form.phrase_hierarchy`, `motif.thematic_identity`) et les modules `a_retirer_du_langage`/`hors_perimetre_midi_symbolique` (audio, spectral, microtonal, realization) ne sont jamais promus dans le langage symbolique ; ils sont listés en `not_promues` au registre. Aucun module audio/spectral/microtonal n'est une unité prouvée. Le catalogue restant est nommé comme tel, jamais présenté comme langage branché : seules les unités prouvées ci-dessus sont sélectionnables.

## Rejeu section par section

1. `python3 -m json.tool analysis/knowledge/composition_vocabulary.json` ; 2. garde-fous verts : `python3 analysis/validation/r47_vocabulary_guard.py` et `python3 analysis/validation/r48_promotion_guard.py` ; 3. contre-cas rouges attendus : `python3 analysis/validation/r47_vocabulary_guard.py --countercase` et `python3 analysis/validation/r48_promotion_guard.py --countercase` (échec nommé, code 1) ; 4. relecture des `evidence_refs` contre l'inventaire et les rapports cités.

