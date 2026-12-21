# D09 — Frontière entre modalité jazz MIDI et canaux modaux écrits (chantier 38)

## Objet

Contrôler que les findings de modalité jazz sur MIDI (rotations modernes
conditionnelles) et les canaux modaux écrits historiques (finales, ambitus,
familles) restent séparés en étiquettes et en conclusions. Périmètre :
`detectors.py`, `modal_bass_context.py`, `written_modal_context.py` (et, pour
la provenance des noms de rotation, `cp_profiles.py:79-80`), parcours natif
borné sur HR-214, rapports écrits C11/C12 déjà générés
(`modal-cadences-closure.md`, `written-modal-context-execution.md`). Aucune
suite de tests créée ni exécutée. Aucun nouveau registre.

## Canal MIDI jazz — champs réellement émis (parcours HR-214)

Parcours natif borné (code 0) :

    PYTHONPATH=$PWD/analysis python3 -m anamu_analysis --repo . analyse \
        docs/courses/berklee/HR-214/exemple.mid --midi-profile gm1 \
        --out /mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/h38d09/hr214-cli

Entrée : `docs/courses/berklee/HR-214/exemple.mid`, SHA-256
`54a0c786d31bfc8980ab78af43bef803a146a9ab92cb77be79bf7a01426b35f3`, commit
`9bc8be7aa48251c71dfff7110d273a478b326e9d`. Rapport : 679 observations, dont
exactement quatre findings à concept modal, tous sur 0–15278 :

| Finding (detector / kind) | `observed` (champs) | Candidats (champs) | Conclusion portée |
|---|---|---|---|
| `tonal_context` / `modal_bass_context` (`detectors.py:611`) | `attack_counts_by_pc`, `bass_center_pc`, `bass_events`, `bass_midi_key`, `bass_support_ticks`, `center_and_modal_function`, `complete_observed_modes_at_bass`, `exact_compatible_modes_at_bass`, `key_up_gaps_ticks`, `note_ticks_by_pc`, `observed_pitch_classes`, `relation`, `source_partition`, `span_ticks`, `support_spans_ticks`, `upper_note_ids`, `upper_pitch_classes` | 7 × `mode_rotation`, `bass_center_pc`, `equivalent_ionian_center_pc`, `collection`, `observed_degree_intervals`, `missing_pitch_classes`, `complete_collection_observed`, `outside_*`, `equivalent_mode_centers`, `best_by_both_observation_counts` | `center_and_modal_function=not_established` ; rotation exacte **conditionnée** au grave ré pris comme centre : `exact_compatible_modes_at_bass=['dorian']` |
| `tonal_context` / `modal_bass_cadential_confrontation` (`detectors.py:626`) | mêmes champs de support, plus `cadential_candidate_count`, `dominant_edge_candidate_count`, `phrase_closure`, `readings_independent` | 1 paquet `{modal_candidates, cadential_candidates, dominant_edge_candidates}` reprenant les candidats ci-dessus ; `tonic_modes` des candidats cadentiels = `major`/`minor` seulement (`tonal_relations.py:16`) | `center_and_modal_function=not_established`, `phrase_closure=not_established` ; lectures concurrentes, aucune ne réfute l'autre |
| `tonal_context` / `bass_free_modal_compatibility` (`detectors.py:644`) | `abstention_reason`, `active_frame_ticks`, `attack_count(s)_by_pc`, `bass_condition`, `bass_condition_required`, `candidate_rotation_count`, `center_and_modal_function`, `collection_selection_basis`, `complete/exact_compatible_collections`, `distinct_pitch_class_count`, `elected_center_pc`, `elected_mode_rotation`, `equivalent_centers_by_retained_collection`, `frame_count/spans`, `minimum_distinct_pitch_classes`, `note_ids/ticks_by_pc`, `observed_pitch_classes`, `relation`, `retained_collection_ionian_center_pcs`, `segment_gap_ticks`, `span_ticks`, `status`, `window_source` | 7 × `mode_rotation`, `center_pc`, `equivalent_ionian_center_pc`, `collection`, degrés/manquantes/extérieures, `complete_collection_observed`, `exact_compatible`, `equivalent_mode_centers`, `center_established`, `retained_collection_ionian_center_pc`, `collection_selection_basis` | `elected_center_pc=null`, `elected_mode_rotation=null`, `center_established=false`, `bass_condition_required=false` : sept rotations de la collection de do, aucun centre élu |
| `contrapuntal_context` / `diatonic_collection_endpoint_evidence` (`detectors.py:769`, `cp_profiles.modal_endpoint_profile`) | `attack_count(s)_by_pc`, `best_outside_*`, `boundaries`, `excluded_source_lines`, `line_profiles`, `note_ticks_by_pc`, `observed_pitch_classes`, `relation`, `span_ticks` | 14 × `collection_base_pc`, `pitch_classes`, `outside_*`, `mode_rotation`, `center_pc`, `terminal/interruption_support_note_ids`, `step_approaches` | candidats d'extrémité de lignes source, sans sélection de mode historique ni de finalis (docstring `cp_profiles.py:87`) |

Balayage du rapport complet : **0 occurrence** des champs et valeurs
historiques `"historical_family"`, `protus`, `deuterus`, `tritus`,
`tetrardus`, `"historical_systems"`, `natural_reference_final_pc`,
`written_final_letters`, `"final_key"`, `final_diatonic_index` ; dans les
findings modaux, `authentic`/`plagal` n'apparaissent qu'en négation dans les
limites du finding d'extrémité. Les seuls `ambitus_*` du canal MIDI sont
`ambitus_keys`/`ambitus_semitones` des profils de lignes source (étendue
observée min/max, `cp_profiles.py`) : descripteurs d'étendue génériques, sans
forme authentique/plagale ni finale — distincts des hypothèses d'ambitus
écrites, qui portent `form`, `final_key` et bornes idéales. Le mot `historical` n'apparaît que dans les `not_established`
(négations) : 1× dans `modal_bass_context` (« no established … historical mode
or style »), 1× dans `bass_free_modal_compatibility` (« not historical
modes »), 2× dans `diatonic_collection_endpoint_evidence` (« not historical
authentic/plagal modes », « no historical finalis … »), 0× dans la
confrontation — **jamais dans `observed` ni dans les candidats**. Aucun finding
MIDI jazz n'émet donc famille historique ni finalis.

Point de nommage examiné sans fuite : le finding sans basse réutilise le
concept `harmony.modal_bass_center`, mais son contenu porte
`bass_condition_required=false` et des centres élus `null` ; l'étiquette de
concept ne fait émettre aucun champ de basse ni d'historique (contrat déjà
documenté dans `h38-bass-free-modes-execution.md`).

## Canal écrit — champs réellement émis (C11/C12)

Le canal écrit n'est pas un finding MIDI : il est émis sous
`historical_modal_evidence` dans les sections écrites
(`mensuration_relations.py:135`), consommé par le parcours C12
(`analysis/validation/c12_native.py:38-58`) et les rapports C11/C12 existants.

Champs du canal (`written_modal_context.py:191-206`, plus
`source_part_declarations` et `tenor_selection_basis` ajoutés par
`mensuration_relations.py:133-134`) :

- **Niveau canal** : `span_ticks`, `system`, `declared_tenor`, `line_profiles`
  (fins de lignes observées : `last_key`, degrés écrits, bornes),
  `written_inflections` (altérations écrites localisées, statut d'armure,
  `editorial_or_historical_ficta=not_established`),
  `observed_cadential_goal_counts` (destinations C11 comptées en formules et
  dates distinctes), `candidates`, `historical_mode='not_established'`,
  `historical_ficta='not_established'`.
- **Par candidat** : `center_pc`, `collection_base_pc`, `rotation`,
  `historical_family`, `natural_reference_final_pc`,
  `transposition_semitones_mod12`, `historical_systems`, `outside_*`,
  `endpoint_note_ids`, `boundary_endpoint_note_ids`, `cadential_goals`,
  `plagal_bass_goals`, `goal_hierarchy_relative_to_center`,
  `written_final_letters`, `line_ranges`.
- **Par hypothèse d'ambitus** (`ambitus_hypotheses`, `octave_species_evidence`) :
  `form` (`authentic`/`plagal`), `final_key`, `final_diatonic_index`, bornes
  idéales en clés et degrés écrits, écarts et notes extérieures, segments
  d'espèce d'octave (quinte/quarte) avec degrés manquants, inflexions et
  traversées conjointes contiguës.

Garde-fous vérifiés dans le code émetteur (`written_modal_context.py:162-166,
191-194`) : la rotation moderne héritée du profil de collection n'est traduite
en famille historique que pour les six noms à lettre naturelle
(ionien→ionian, dorien→protus, phrygien→deuterus, lydien→tritus,
mixolydien→tetrardus, éolien→aeolian) ; **locrian est écarté**
(`natural_letter is None` → candidat ignoré) ; en système `eight`, ionien et
éolien sont écartés ; `historical_systems` vaut `['twelve']` pour ces deux
derniers, `['eight','twelve']` sinon ; les candidats restent restreints aux
collections déjà sélectionnées par le profil, tous conservés sans élection —
`historical_mode` reste `not_established` au niveau canal. Les rapports C11
(`modal-cadences-closure.md:9`, « le dernier son grave n'est jamais imposé
comme finalis ») et C12 (`written-modal-context-execution.md:5-7`, systèmes à
huit/douze modes « pas équivalents aux sept rotations diatoniques modernes »,
familles « références conditionnelles ») énoncent la même frontière. Aucun
finding écrit n'élit donc une rotation jazz comme mode historique : la
co-présence de `rotation` et `historical_family` dans un même candidat est la
traduction conditionnelle documentée, pas une élection.

## Conclusion

**Aucune fuite constatée.** Les deux canaux restent séparés en étiquettes et
en conclusions : côté MIDI, rotations modernes conditionnelles sans famille,
sans finalis, sans centre élu ; côté écrit, finales/ambitus/familles
conditionnels sans mode historique élu. Aucune correction de code n'est donc
requise et aucun nouveau parcours correctif n'a été nécessaire ; aucun nouveau
registre n'est créé (le présent rapport est le seul livrable). Limite de
périmètre : le balayage lexical et le parcours portent sur les émetteurs du
périmètre déclaré et sur HR-214 ; ils ne certifient pas d'autres entrées.
