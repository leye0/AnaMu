"""Evaluate explicit harmonic intentions with the existing analysis evidence.

No new theory rules, generation, or scalar aesthetic ranking. A missing
witness is not a refutation, and a matching structural slot is not a literal
degree. Coordinates are the spec's own system, either MIDI ticks on the
supplied realization or score ticks on the written route; the two systems
never mix within one report. The formula kind also reads the jazz
templates of the shared ``JAZZ_FORMULAS`` registry as emitted on the
observed-MIDI route (``observed_midi_idiom_candidate``), carrying their
route witnesses and attestation verbatim; no note, voicing or substitution
intention is generated or asserted by that reading.
"""
from .harmonic_syntax import FORMULAS

_COORDINATE_SYSTEMS=('midi_ticks','score_ticks')
# Intent kinds admitted on each route. The MIDI route keeps every kind; the
# written route admits only the kinds whose observations the
# score_notation_context detector actually emits on score ticks
# (metric reduction, phrase hierarchy, composite layer). Formula kinds and
# the other MIDI-only families have no written rows to match against.
_KINDS_BY_SYSTEM={
    'midi_ticks':None,
    'score_ticks':('metric_reduction','phrase_hierarchy','composite_layer'),
}
# Detector expected per intent kind on each route: the written route reads
# its H26 findings from score_notation_context, never from the MIDI
# detectors, so a same-system spec cannot silently fall back to MIDI rows.
_DETECTOR_BY_SYSTEM={
    'midi_ticks':None,
    'score_ticks':{'metric_reduction':'score_notation_context',
                   'phrase_hierarchy':'score_notation_context',
                   'composite_layer':'score_notation_context'},
}

FIELDS={
    'formula':('name','tonic_pc','mode','terminal','intervention_kind',
               'dominant_route_name','preparation_quality','submediant_label',
               'route_attestation_status'),
    'associated_ii':('target_pc','dominant_relation','destination_status'),
    'dominant_chain':('target_pc','dominant_count'),
    'cadential_arrival':('candidate_tonic_pc','dominant_quality','mode','relation'),
    'tonal_installation':('continuation_evidence','reference_pc','destination_pc','reference_mode','destination_mode'),
    'composite_layer':('basis','kind','single_chord_model_status','has_layer_continuation'),
    'persistent_support':('support_midi_key','support_type','support_event_count',
                          'source_track','source_channel','register_role','other_collection_count'),
    'constant_structure':('stacking_regime','registered_shift_semitones','background_status'),
    'dominant_continuation':('root_pc','target_pc','outcome','evidence_status','functional_evidence_status'),
    'metric_reduction':('support','level','window_index','in_coarsest_supported_partition',
                        'repeated_registered_attack_pattern','stable_registered_bass',
                        'pitch_classes','exact_reading','reading_count','lowest_interval',
                        'collection_basis','collection_reading','collection_root_pc',
                        'collection_template','irregular_root_pc','irregular_template',
                        'irregular_mode','irregular_basis','irregular_registered_bass'),
    'phrase_hierarchy':('policy','policies','alternative_id','unit_count','internal_cut_ticks',
                        'boundaries_crossed_by_return_count','boundaries_crossed_by_return_ticks',
                        'refines_alternative_ids','refined_by_alternative_ids',
                        'nonnested_with_alternative_ids','has_different_target_interior_return',
                        'different_target_interior_return_count',
                        'returns_with_interior_arrival_count','references','selection'),
    'plagal_unit':('target_pc','mode','start_degree','preparation_degrees',
                  'preparation_families','neapolitan_preparation','anchor_shape'),
}
KINDS={'harmonic_formula_candidate':'formula','observed_midi_idiom_candidate':'formula','associated_ii_path':'associated_ii',
       'extended_dominant_chain':'dominant_chain','cadential_shape':'cadential_arrival',
       'tonal_installation_comparison':'tonal_installation','composite_harmony_profile':'composite_layer',
       'persistent_bass_support':'persistent_support','persistent_interior_support':'persistent_support',
       'constant_layer_structure':'constant_structure',
       'dominant_context_occurrence':'dominant_continuation',
       'metric_harmonic_reduction':'metric_reduction',
       'harmonic_phrase_hierarchy':'phrase_hierarchy',
       'plagal_unit_candidate':'plagal_unit'}
DETECTOR={'formula':'jazz_voicing_context','associated_ii':'jazz_voicing_context',
          'dominant_chain':'jazz_voicing_context','cadential_arrival':'cadential_context',
          'tonal_installation':'tonal_context','composite_layer':'jazz_voicing_context',
          'persistent_support':'contrapuntal_context',
          'constant_structure':'jazz_voicing_context',
          'dominant_continuation':'jazz_voicing_context',
          'metric_reduction':'tonal_continuation',
          'phrase_hierarchy':'tonal_continuation',
          'plagal_unit':'jazz_voicing_context'}
_DOMINANT_OUTCOMES=('target_arrival','tritone_substitute_arrival_candidate',
                    'target_dominant_continuation','deceptive_shape_candidate',
                    'parallel_dominant_shape','other_observed_destination',
                    'no_next_anchor_within_horizon','confounded_next_anchor','out_of_contract')
_DOMINANT_EVIDENCE_STATUSES=('supported_by_direct_reference_arrival_in_segment',
                             'deceptive_with_supported_mode',
                             'observed_continuation_without_segment_target_support',
                             'not_observable_within_horizon_abstention',
                             'abstention_out_of_contract_not_classified')
_DOMINANT_FUNCTIONAL_KEYS={'function_status','tonal_function_established','evidence_status',
                           'segment','target_pc','is_abstention','abstention_reason',
                           'excluded_from_contrast_outcome_counts','prior_target_support',
                           'later_target_support','deceptive_mode_support','deferred_outcome',
                           'deferred_arrival_tick','substitute_target_modes','basis'}
# H26 metric reduction: the detector's own vocabularies only. Support values
# come from harmonic_reduction.observe(); templates from its CHORD_TEMPLATES.
_METRIC_SUPPORTS=('literal_invariant_collection','repeated_registered_attack_projection','unresolved')
_METRIC_TEMPLATES=('major_triad','minor_triad','diminished_triad','augmented_triad',
                   'major_minor_seventh_pitch_set','major_seventh','minor_seventh',
                   'half_diminished_seventh','diminished_seventh','major_sixth','minor_sixth')
_IRREGULAR_MODES=('whole_texture','upper_over_registered_bass')
_IRREGULAR_BASES=('explicit_stepwise_elaboration','independent_bass_and_upper_collection',
                   'nonrepeating_accumulation')
# H26 phrase hierarchy: policy names emitted by harmonic_phrase_hierarchy
# (specs there); the two formal-role policies occur on the MIDI route as
# grouped/emitted alternatives, the written-route rows are filtered below.
_PHRASE_POLICIES=('local_arrival_partition','articulation_supported_partition',
                  'metric_aligned_arrival_partition','shared_reference_partition',
                  'formal_role_span_partition','formal_role_unit_partition')
# Plagal unit: anchor shapes and preparation families emitted by the
# functional-unit sweep (functional_units.plagal_row / plagal_preparation).
# MIDI route only: the kind is absent from the score_ticks admission list
# above, whose detector never emits plagal candidates.
_PLAGAL_ANCHOR_SHAPES=('surrounding_tonic','isolated_preparation_tonic',
                       'start_degree_preparation_tonic')
_PLAGAL_FAMILIES=('diatonic_predominant','french_sixth','italian_sixth','neapolitan')
# Formula intervention kinds: the closed vocabulary actually emitted by
# functional_units and carried verbatim by a formula candidate -- its
# ``interventions`` (substitutions of the three applied-dominant kinds,
# the adjacent-predominant interpolation and the pleonastic pair) and
# the unit's edge alternatives (substitutions iv_for_ii / tonic heads /
# deceptive tonic, and Beaudet deviations types 1-4, the dry jump being
# type 4). Interpolated template positions ride under their own basis
# ``interpolation_candidate`` and are never a realized position. Any
# other kind is rejected at spec validation, never silently ignored.
_INTERVENTION_SUBSTITUTIONS=('applied_dominant_substitution_candidate',
                             'iv_for_ii_substitution_candidate',
                             'tonic_substitute_head_candidate',
                             'tonic_substitute_deceptive_candidate')
_INTERVENTION_INTERPOLATIONS=('applied_dominant_interpolation_candidate',
                              'adjacent_predominant_interpolation_candidate',
                              'pleonastic_pair_candidate',
                              'interpolation_candidate')
_INTERVENTION_DEVIATIONS=('deviation_type1_semantic_reinterpretation_candidate',
                          'deviation_type2_enharmonic_reinterpretation_candidate',
                          'deviation_type3_chromatic_glide_candidate',
                          'jump_to_dominant_candidate')
_INTERVENTION_KINDS=_INTERVENTION_SUBSTITUTIONS+_INTERVENTION_INTERPOLATIONS+_INTERVENTION_DEVIATIONS
# Substitution mechanisms (applied substitution and the edge substitutions)
# share the structural-substitution semantics of a formula position: a
# candidate whose only support is one stays substitution_only unless the
# spec allows structural substitution. Interpolation and deviation kinds
# are observed interventions and never, by themselves, a realized slot.
_INTERVENTION_SUBSTITUTION_KINDS=frozenset(_INTERVENTION_SUBSTITUTIONS)

def _extract(o,index):
    kind=KINDS.get(o['kind'])
    if kind is None:return []
    if kind=='cadential_arrival':
        a=o['observed']
        return [dict(x,span_ticks=[a['anchor_span_ticks'][0],a['arrival_tick']],mode=mode,
                     observation_index=index) for x in o['candidate_interpretations'] for mode in (x['tonic_modes'] or [None])]
    if kind=='composite_layer':
        # One observation aggregates every scoped composite candidate; the
        # score-notation profile shares the kind name but carries score ticks,
        # never MIDI coordinates, and is excluded by the caller (detector).
        return [dict(x,span_ticks=list(x['span_ticks']),
                     has_layer_continuation=bool(x.get('layer_continuation_candidates')),
                     observation_index=index) for x in o['candidate_interpretations']]
    if kind=='persistent_support':
        # One observation per persistent support. The bass and interior
        # detectors name their key/count differently (bass_midi_key /
        # bass_event_count vs support_midi_key / support_event_count) but
        # share support_type and span_ticks; normalise only the fields the
        # intent predicate may name. A bass support is the unique lowest
        # key, hence register_role 'bass' by construction; an interior
        # support keeps its per-phase relative ranks, collapsed to the sole
        # distinct rank when uniform, else None (mixed). The observed
        # relation/state and source partition ride along untouched: no
        # pedal function is certified here either.
        rows=[]
        for x in o['candidate_interpretations']:
            if o['kind']=='persistent_bass_support':
                key,count,role=x.get('bass_midi_key'),x.get('bass_event_count'),'bass'
                collections=len({tuple(s.get('upper_pitch_classes') or ())
                                 for s in x.get('upper_sonorities') or ()
                                 if s.get('upper_pitch_classes')})
            else:
                key,count=x.get('support_midi_key'),x.get('support_event_count')
                roles={p.get('register_role') for p in x.get('phases') or ()}
                role=roles.pop() if len(roles)==1 else None
                collections=x.get('other_collection_count')
            part=x.get('source_partition') or {}
            rows.append(dict(x,span_ticks=list(x['span_ticks']),support_midi_key=key,
                             support_event_count=count,register_role=role,
                             source_track=part.get('track'),source_channel=part.get('channel'),
                             other_collection_count=collections,observation_index=index))
        return rows
    if kind=='metric_reduction':
        # One observation carries the whole window inventory plus, separately,
        # the irregular candidates and the coarsest supported partition. Each
        # emitted window becomes one row at its exact span; the collection
        # readings are named by their fields only (no chord is synthesized).
        # Irregular candidates keep their own span and basis and are never
        # merged into the metric partition: they ride as distinct rows whose
        # collection_basis is 'irregular_candidate', so an intent cannot
        # promote them to a selected metric window. Caller guarantees
        # coordinate_system midi_ticks (score rows are filtered there).
        observed=o['observed']
        partition=set(observed.get('coarsest_supported_partition') or ())
        rows=[]
        for w in observed.get('windows') or ():
            readings=w.get('exact_collection_readings') or ()
            rows.append(dict(
                span_ticks=list(w['span_ticks']),support=w.get('support'),
                level=w.get('level'),window_index=w.get('window_index'),
                in_coarsest_supported_partition=w.get('window_index') in partition,
                repeated_registered_attack_pattern=bool(w.get('repeated_registered_attack_pattern')),
                stable_registered_bass=bool(w.get('stable_registered_bass')),
                pitch_classes=list(w.get('pitch_classes') or ()),
                exact_reading=(readings[0] if readings else None),
                reading_count=len(readings),
                lowest_interval=(readings[0].get('lowest_key_interval') if readings else None),
                collection_basis='metric_window',collection_reading=None,
                collection_root_pc=None,collection_template=None,
                irregular_root_pc=None,irregular_template=None,irregular_mode=None,
                irregular_basis=None,irregular_registered_bass=None,
                observation_index=index))
        candidate=(o.get('candidate_interpretations') or [{}])[0] or {}
        for context in candidate.get('irregular_reduction',{}).get('contexts') or ():
            for cand in context.get('candidates') or ():
                rows.append(dict(
                    span_ticks=list(cand['span_ticks']),support='irregular_candidate',
                    level=None,window_index=context.get('window_index'),
                    in_coarsest_supported_partition=False,
                    repeated_registered_attack_pattern=False,
                    stable_registered_bass=False,
                    pitch_classes=list(cand.get('core_pitch_classes') or ()),
                    exact_reading=None,reading_count=0,lowest_interval=None,
                    collection_basis='irregular_candidate',collection_reading=None,
                    collection_root_pc=None,collection_template=None,
                    irregular_root_pc=cand.get('root_pc'),
                    irregular_template=cand.get('template'),
                    irregular_mode=cand.get('mode'),
                    irregular_basis=cand.get('basis'),
                    irregular_registered_bass=cand.get('registered_bass'),
                    observation_index=index))
        return rows
    if kind=='phrase_hierarchy':
        # One observation carries every emitted alternative partition over
        # the same span, the refinement/nonnested relations between them
        # and returns containing interior arrivals. Each emitted
        # (alternative, policy) pair becomes one row at the alternative's
        # exact span: equal partitions grouped under several policies keep
        # the full policies list, a refinement never discards a nonnested
        # competitor (it stays a scoped row, reported as other_reading when
        # unmatched), and a return crossing an internal cut is counted on
        # that row without cancelling the cut. No policy is elected
        # (selection stays 'not_established') and no cut is certified a
        # phrase boundary. Internal cuts are the complete emitted list,
        # not the observed summary's cuts truncated at twelve. Caller
        # guarantees coordinate_system midi_ticks (score rows filtered).
        candidate=(o.get('candidate_interpretations') or [{}])[0] or {}
        returns=candidate.get('returns_with_interior_arrivals') or ()
        different=sum(1 for n in returns if n.get('different_target_arrival_ids'))
        refines={};refined_by={};nonnested={}
        for rel in candidate.get('partition_relations') or ():
            if rel.get('relation')=='partition_refinement':
                refines.setdefault(rel.get('fine_id'),[]).append(rel.get('coarse_id'))
                refined_by.setdefault(rel.get('coarse_id'),[]).append(rel.get('fine_id'))
            elif rel.get('relation')=='nonnested_competing_partitions':
                ids=rel.get('alternative_ids') or ()
                if len(ids)==2:
                    nonnested.setdefault(ids[0],[]).append(ids[1])
                    nonnested.setdefault(ids[1],[]).append(ids[0])
        rows=[]
        for alt in candidate.get('alternatives') or ():
            boundaries=alt.get('internal_boundaries') or ()
            cuts=[b['tick'] for b in boundaries]
            crossed=[b['tick'] for b in boundaries if b.get('crossing_return_ids')]
            policies=list(alt.get('policies') or ())
            for policy in policies or [None]:
                rows.append(dict(
                    span_ticks=list(alt.get('span_ticks') or o.get('span_ticks')
                                    or candidate.get('span_ticks')),
                    policy=policy,policies=list(policies),
                    alternative_id=alt.get('id'),
                    unit_count=len(alt.get('units') or ()),
                    internal_cut_ticks=list(cuts),
                    boundaries_crossed_by_return_count=len(crossed),
                    boundaries_crossed_by_return_ticks=list(crossed),
                    refines_alternative_ids=list(refines.get(alt.get('id'),())),
                    refined_by_alternative_ids=list(refined_by.get(alt.get('id'),())),
                    nonnested_with_alternative_ids=list(nonnested.get(alt.get('id'),())),
                    has_different_target_interior_return=bool(different),
                    different_target_interior_return_count=different,
                    returns_with_interior_arrival_count=len(returns),
                    references=[dict(r) for r in alt.get('references') or ()],
                    selection=alt.get('selection'),
                    observation_index=index))
        return rows
    if kind=='plagal_unit':
        # One observation per plagal_unit_candidate emitted by the
        # jazz_voicing_context functional sweep. The row's own span_ticks
        # scopes the match; observed start/preparation degrees, the
        # preparation families and the neapolitan abstention ride along
        # untouched: cadence, phrase boundary and closure stay
        # not_established in the row and are never predicates here.
        x=o['observed']
        return [dict(x,span_ticks=list(x['span_ticks']),observation_index=index)]
    if kind=='dominant_continuation':
        # One observation per dominant_context_occurrence. The detector's
        # finding span is [anchor_tick, following_anchor_tick]; an occurrence
        # without a following anchor keeps that degenerate detector span and
        # therefore never matches a valid intent span. root_pc, target_pc,
        # outcome, the flat evidence_status and the structured
        # functional_evidence_status ride along untouched: no function,
        # centre or cadence is elected here.
        x=o['observed']
        span=(list(o['span_ticks']) if o.get('span_ticks')
              else [x['anchor']['tick'],(x.get('following_anchor') or x['anchor'])['tick']])
        return [dict(x,span_ticks=span,observation_index=index)]
    if kind=='formula':
        if o['kind']=='observed_midi_idiom_candidate':
            # Jazz templates (JAZZ_FORMULAS) on the observed-MIDI route:
            # only the candidates attested in formula position
            # (ii_V_arrival, turnaround_candidate) become formula rows,
            # carrying the candidate's own jazz_template name, target
            # tonic, dominant route, preparation quality, submediant
            # label and route attestation verbatim. Dominant
            # destinations/chains (compatible_only_not_attested),
            # blues windows and cyclic projected returns are never
            # formula rows: motion compatibility and projected repeats
            # stay distinct from attestation in formula position, and
            # no mode is derived here (mode stays None).
            x=o['observed']
            if x.get('kind') not in ('turnaround_candidate','ii_V_arrival'):
                return []
            name=x.get('jazz_template') or (
                'jazz_turnaround' if x['kind']=='turnaround_candidate'
                else 'jazz_ii_dominant_tonic')
            return [dict(x,name=name,tonic_pc=x.get('target_pc'),mode=None,
                         terminal='tonic_arrival',
                         span_ticks=list(x.get('span_ticks') or o.get('span_ticks')),
                         intervention_kinds=[],intervention_anchors={},
                         _position_ticks={},observation_index=index)]
        # One row per formula candidate at its exact span. The candidate
        # carries its unit's interventions verbatim (anchor indices, not
        # ticks) and, for an extended suffix, one interpolated position
        # under its own basis. Intervention ticks are recovered only from
        # the candidate's own positions (realized template anchors) and
        # its interpolated_position anchor; an intervention touching an
        # anchor outside the candidate's realized+interpolated anchors is
        # not scoped to this candidate and is not reported here. The
        # candidate's ``interventions`` list alone cannot name edge
        # deviation/substitution kinds: those ride on the sibling
        # functional-unit observation, matched here by unit_indices and
        # anchor indices, never by overlapping spans.
        rows=[]
        position_ticks={p['anchor_index']:p['anchor']['tick'] for p in o['observed'].get('positions') or ()
                        if p.get('anchor_index') is not None and (p.get('anchor') or {}).get('tick') is not None}
        for pos in o['observed'].get('interpolated_positions') or ():
            anchor=pos.get('anchor') or {}
            if pos.get('anchor_index') is not None and anchor.get('tick') is not None:
                position_ticks[pos['anchor_index']]=anchor['tick']
        rows.append(dict(o['observed'],span_ticks=list(o['span_ticks']),intervention_kinds=[],
                         intervention_anchors={},observation_index=index,
                         _position_ticks=position_ticks))
        return rows
    x=o['observed']
    if kind=='associated_ii':
        # Incoming applied preparation is evidence, not part of the ii onset.
        a=x['anchors']
        span=[a[0]['tick'],a[-1]['tick']]
    elif kind=='tonal_installation':
        span=[x['reference_arrival']['tick'],x['destination_arrivals'][0]['tick']]
        x=dict(x,reference_pc=x['reference_center']['pc'],destination_pc=x['destination_center']['pc'],
               reference_mode=x['reference_center']['mode'],destination_mode=x['destination_center']['mode'])
    else:span=x['span_ticks']
    return [dict(x,span_ticks=span,observation_index=index)]

def evaluate_harmonic_intent(observations,execution,spec,end_tick,profile):
    """An ordered set of explicit required/avoided observations, scoped by ticks.

    The spec names its coordinate system explicitly (``midi_ticks`` or
    ``score_ticks``); every row is then taken only from observations emitted
    in that system and, for the kinds routed per system, only from the
    detector of that route. The two routes may coexist in one report without
    ever matching each other's spans. On the MIDI route the H26 kinds keep
    their detector (``tonal_continuation``); on the written route they are
    read from ``score_notation_context`` only. ``profile`` gates the MIDI
    route (``gm1`` required as before); the written route is gated by the
    score detector's own execution status instead.
    """
    constraints=spec.get('constraints')
    if not isinstance(constraints,list) or not 1<=len(constraints)<=64:
        raise ValueError('harmonic intent requires 1–64 constraints')
    system=spec.get('coordinate_system')
    if system not in _COORDINATE_SYSTEMS:
        raise ValueError('harmonic intent requires explicit midi_ticks or score_ticks coordinates')
    route_kinds=_KINDS_BY_SYSTEM[system]
    route_detectors=_DETECTOR_BY_SYSTEM[system]
    def _detector_for(kind):
        return route_detectors[kind] if route_detectors else DETECTOR[kind]
    def _in_system(o):
        # Every observation the intent may read carries its coordinate
        # system in observed; the MIDI-only families are implicitly
        # midi_ticks (their findings predate the field) and are therefore
        # never in_system on the written route, whose admitted kinds are
        # exactly those that declare it.
        return (o.get('observed') or {}).get('coordinate_system','midi_ticks')==system
    rows={k:[] for k in FIELDS}
    for i,o in enumerate(observations):
        k=KINDS.get(o['kind'])
        if not k or (route_kinds is not None and k not in route_kinds):
            continue
        if o['detector']!=_detector_for(k) or not _in_system(o):
            continue
        rows[k].extend(_extract(o,i))
    # Formula intervention kinds ride on the candidate's own interventions
    # and on the sibling functional-unit observation's edges/interventions.
    # The unit is matched by the candidate's unit_indices (start,end anchor
    # indices), never by overlapping spans; only interventions whose every
    # anchor index is a realized or interpolated anchor of the candidate
    # are scoped to it. Kinds outside the closed emitted vocabulary are
    # never reported here (and are rejected in a spec, below).
    if system=='midi_ticks':
        formula_detector=_detector_for('formula')
        units_by_indices={}
        for i,o in enumerate(observations):
            if o.get('kind')!='functional_unit_candidate' or o.get('detector')!=formula_detector:
                continue
            if not _in_system(o):
                continue
            u=o.get('observed') or {}
            key=(u.get('start_index'),u.get('end_index'))
            if key[0] is not None and key[1] is not None:
                units_by_indices.setdefault(key,[]).append((i,u))
        for row in rows['formula']:
            position_ticks=row.pop('_position_ticks',{})
            kinds=[];anchors={}
            def _record(ikind,indices):
                if ikind not in _INTERVENTION_KINDS:
                    return
                ticks=[position_ticks[idx] for idx in indices if idx in position_ticks]
                if len(ticks)!=len(indices):
                    return
                entry={'kind':ikind,'anchor_indices':list(indices),'ticks':ticks}
                if ikind=='interpolation_candidate':
                    entry['basis']='interpolation_candidate'
                kinds.append(ikind)
                anchors.setdefault(ikind,[]).append(entry)
            for iv in row.get('interventions') or ():
                if isinstance(iv,dict) and iv.get('kind') in _INTERVENTION_KINDS:
                    _record(iv['kind'],list(iv.get('indices') or ()))
            for pos in row.get('interpolated_positions') or ():
                if isinstance(pos,dict) and pos.get('anchor_index') is not None:
                    # The interpolated position itself is the interpolation
                    # intervention, reported under its own basis even when a
                    # unit intervention (adjacent/pleonastic) also covers
                    # the same anchor.
                    _record('interpolation_candidate',[pos['anchor_index']])
            key=tuple(row.get('unit_indices') or ())
            for _,u in units_by_indices.get(key,()):
                rows_ticks={r.get('anchor_index'):(r.get('anchor') or {}).get('tick')
                            for r in u.get('rows') or ()
                            if r.get('anchor_index') is not None}
                def _record_edge(ikind,indices,ticks_by_anchor):
                    if ikind not in _INTERVENTION_KINDS:
                        return
                    ticks=[ticks_by_anchor[idx] for idx in indices if idx in ticks_by_anchor]
                    if len(ticks)!=len(indices):
                        return
                    entry={'kind':ikind,'anchor_indices':list(indices),'ticks':ticks}
                    kinds.append(ikind)
                    anchors.setdefault(ikind,[]).append(entry)
                for e in u.get('edges') or ():
                    eidx=list(e.get('indices') or ())
                    for alt in e.get('alternatives') or ():
                        ak=alt.get('kind') if isinstance(alt,dict) else None
                        if ak not in _INTERVENTION_KINDS:
                            continue
                        if ak in ('deviation_type1_semantic_reinterpretation_candidate',
                                  'deviation_type2_enharmonic_reinterpretation_candidate'):
                            aidx=alt.get('anchor_index')
                            if aidx is None or aidx not in position_ticks:
                                continue
                            _record_edge(ak,[aidx],rows_ticks)
                        else:
                            _record_edge(ak,eidx,rows_ticks)
                for iv in u.get('interventions') or ():
                    if isinstance(iv,dict) and iv.get('kind') in _INTERVENTION_KINDS:
                        _record_edge(iv['kind'],list(iv.get('indices') or ()),rows_ticks)
            # dedupe preserving order; entries already scoped by anchors
            seen=set();ordered=[]
            for k in kinds:
                if k not in seen:
                    seen.add(k);ordered.append(k)
            # Dedupe anchors entries: the candidate and its sibling unit
            # carry the same interventions verbatim; keep one entry per
            # (kind, anchor_indices).
            deduped={}
            for ik,entries in anchors.items():
                seen_idx=set();uniq=[]
                for e in entries:
                    key_e=tuple(e['anchor_indices'])
                    if key_e in seen_idx: continue
                    seen_idx.add(key_e);uniq.append(e)
                deduped[ik]=uniq
            row['intervention_kinds']=ordered
            row['intervention_anchors']=deduped
    else:
        for row in rows['formula']:
            row.pop('_position_ticks',None)
    statuses={x['id']:x['status'] for x in execution}
    scope_kinds={'formula':'harmonic_syntax_scope','associated_ii':'harmonic_path_scope','dominant_chain':'harmonic_path_scope',
                 'constant_structure':'layered_harmony_scope','dominant_continuation':'dominant_contrast_scope',
                 'plagal_unit':'functional_unit_scope'}
    scope_blocked={k for k,v in scope_kinds.items() if any(o['kind']==v and o['observed'].get('status')!='observed' for o in observations)}
    # A composite profile that stopped on its partition budget is partial
    # evidence: the affected constraints are blocked, never not_demonstrated.
    # Other non-observed budgets (note/slice/pair) abort the detector outright;
    # the blocked detector status above already covers it. On the written
    # route the equivalent partial budget arrives under the score detector
    # and its own coordinate system, and blocks the same kind there.
    composite_blocked=any(o['kind']=='composite_harmony_profile' and o['detector']==_detector_for('composite_layer')
                          and (o['observed'].get('coordinate_system','midi_ticks')==system
                               and o['observed'].get('status')=='partial_partition_budget')
                          for o in observations)
    if composite_blocked:scope_blocked.add('composite_layer')
    # A hierarchy finding that never materialised on the spec's own route is
    # a blocked detector, not a proof that the span has no phrase partition:
    # absence of the finding blocks phrase_hierarchy constraints, it is never
    # read as absence of phrase. A finding emitted at another span still
    # yields not_demonstrated. (A metric_reduction finding that never
    # materialised has no scoped rows at all and its detector status blocks
    # the kind the same way below.)
    if not any(o.get('kind')=='harmonic_phrase_hierarchy'
               and o.get('detector')==_detector_for('phrase_hierarchy')
               and _in_system(o)
               for o in observations):
        scope_blocked.add('phrase_hierarchy')
    result=[];ids=set()
    for c in constraints:
        cid=c['id'];kind=c['kind'];span=c['span_ticks'];expect=c['expect']
        if not isinstance(cid,str) or not cid or cid in ids or kind not in FIELDS:
            raise ValueError('invalid or duplicate harmonic intent identifier/kind')
        if route_kinds is not None and kind not in route_kinds:
            raise ValueError('harmonic intent kind is not admitted on the score_ticks route')
        ids.add(cid)
        if (not isinstance(span,list) or len(span)!=2 or any(type(t)!=int for t in span)
                or not 0<=span[0]<span[1]<=end_tick or expect not in ('require','avoid')):
            raise ValueError('invalid harmonic intent span or expectation')
        match=c['match']
        if not isinstance(match,dict) or not match or set(match)-set(FIELDS[kind]):
            raise ValueError('unknown or empty harmonic intention predicate')
        if kind=='formula' and match.get('name') not in FORMULAS:
            raise ValueError('formula name must identify a shared harmonic syntax template')
        for key,val in match.items():
            if key.endswith('_pc') and (type(val)!=int or not 0<=val<=11):
                raise ValueError('pitch class must be integer 0–11')
            if key=='dominant_count' and (type(val)!=int or val<2):
                raise ValueError('dominant chain count must be at least two')
        for key in ('mode','reference_mode','destination_mode'):
            if key in match and match[key] not in ('major','minor'):
                raise ValueError('mode must be major or minor')
        if 'terminal' in match and match['terminal'] not in ('tonic_arrival','deceptive','open_dominant'):
            raise ValueError('unknown functional terminal')
        if kind=='formula' and 'intervention_kind' in match:
            # Closed emitted vocabulary only: a kind the engine never emits
            # is rejected here, never silently ignored. On the written
            # route the formula kind itself is already rejected above, so
            # this MIDI-only predicate never reaches a score row.
            if match['intervention_kind'] not in _INTERVENTION_KINDS:
                raise ValueError('unknown formula intervention kind')
        if kind=='formula':
            # Jazz route predicates, bounded to the vocabularies the
            # jazz_idioms kernel emits in formula position (registry
            # JAZZ_FORMULAS slot labels and attestation statuses).
            # Generic formula rows carry none of these fields, so a
            # jazz predicate never matches a generic row silently.
            if match.get('dominant_route_name') not in (None,'V','subV'):
                raise ValueError('unknown jazz dominant route')
            if match.get('preparation_quality') not in (None,'minor_quality','half_diminished_quality'):
                raise ValueError('unknown jazz preparation quality')
            if match.get('submediant_label') not in (None,'vi','VI7','bIII7'):
                raise ValueError('unknown jazz submediant label')
            if match.get('route_attestation_status') not in (None,'attested_declared',
                    'conditional_observed_candidate','compatible_only_not_attested','not_attested'):
                raise ValueError('unknown route attestation status')
        if kind=='composite_layer':
            if match.get('basis') not in (None,'source_partition','registered_cut'):
                raise ValueError('unknown composite basis')
            if match.get('kind') not in (None,'distinct_triads','same_triad_doubling','triad_against_other_collection'):
                raise ValueError('unknown composite kind')
            if match.get('single_chord_model_status') not in (None,'compatible','no_compatible_root_present_model'):
                raise ValueError('unknown composite single-chord model status')
            if 'has_layer_continuation' in match and type(match['has_layer_continuation']) is not bool:
                raise ValueError('composite layer continuation must be boolean')
        if kind=='persistent_support':
            if match.get('support_type') not in (None,'one_key_event','contiguous_reattacks'):
                raise ValueError('unknown persistent support type')
            if 'support_midi_key' in match and (type(match['support_midi_key'])!=int
                                                 or not 0<=match['support_midi_key']<=127):
                raise ValueError('persistent support key must be integer 0-127')
            if 'support_event_count' in match and (type(match['support_event_count'])!=int
                                                    or match['support_event_count']<1):
                raise ValueError('persistent support event count must be at least one')
            if match.get('register_role') not in (None,'bass','inner','upper','shared_extreme'):
                raise ValueError('unknown persistent support register role')
            for key in ('source_track','source_channel'):
                if key in match and (type(match[key])!=int or match[key]<0):
                    raise ValueError('persistent support source partition must be non-negative integers')
            if 'other_collection_count' in match and (type(match['other_collection_count'])!=int
                                                       or match['other_collection_count']<2):
                raise ValueError('persistent support other collection count must be at least two')
        if kind=='constant_structure':
            # Bounded to the detector's own stacking/background vocabularies
            # and the registered shift; no functional predicate is admitted
            # (fields outside FIELDS are already rejected above) and no
            # geometry is recomputed here.
            if match.get('stacking_regime') not in (None,'insufficient','pure_fourth','pure_chromatic_cluster',
                                                   'pure_second','pure_third','pure_fifth','mixed'):
                raise ValueError('unknown constant stacking regime')
            if match.get('background_status') not in (None,'held','changed','absent'):
                raise ValueError('unknown constant background status')
            if 'registered_shift_semitones' in match and type(match['registered_shift_semitones']) is not int:
                raise ValueError('constant registered shift must be an integer number of semitones')
        if kind=='dominant_continuation':
            # Bounded to the dominant_contrasts outcome/evidence vocabularies;
            # root_pc/target_pc are already validated as pitch classes above.
            # The structured status may be named by its flat evidence_status
            # string or by a subset dict of the structured object; no functional
            # predicate beyond those observed fields is admitted.
            if match.get('outcome') not in (None,)+_DOMINANT_OUTCOMES:
                raise ValueError('unknown dominant continuation outcome')
            if match.get('evidence_status') not in (None,)+_DOMINANT_EVIDENCE_STATUSES:
                raise ValueError('unknown dominant continuation evidence status')
            fes=match.get('functional_evidence_status')
            if fes is not None:
                if isinstance(fes,str):
                    if fes not in _DOMINANT_EVIDENCE_STATUSES:
                        raise ValueError('unknown dominant functional evidence status')
                elif isinstance(fes,dict):
                    if not fes or set(fes)-_DOMINANT_FUNCTIONAL_KEYS:
                        raise ValueError('unknown dominant functional evidence fields')
                    if fes.get('evidence_status') not in (None,)+_DOMINANT_EVIDENCE_STATUSES:
                        raise ValueError('unknown dominant functional evidence status')
                    if 'target_pc' in fes and (type(fes['target_pc'])!=int
                                                or not 0<=fes['target_pc']<=11):
                        raise ValueError('dominant functional target pitch class must be integer 0-11')
                else:
                    raise ValueError('dominant functional evidence status must be a string or object')
        if kind=='metric_reduction':
            # Bounded to the metric detector's own support/level/template
            # vocabularies and the irregular candidate modes/bases. The
            # collection fields name only the detector's exact readings at
            # the span bounds; no chord, function or hierarchy is admitted
            # here and no geometry is recomputed (fields outside FIELDS are
            # already rejected above).
            if match.get('support') not in (None,)+_METRIC_SUPPORTS+('irregular_candidate',):
                raise ValueError('unknown metric reduction support')
            if match.get('collection_basis') not in (None,'metric_window','irregular_candidate'):
                raise ValueError('unknown metric collection basis')
            if match.get('exact_reading') is not None and not isinstance(match['exact_reading'],dict):
                raise ValueError('metric exact reading must be an object')
            if 'level' in match and (type(match['level'])!=int or not 0<=match['level']<=2):
                raise ValueError('metric level must be integer 0-2')
            if 'window_index' in match and (type(match['window_index'])!=int or match['window_index']<0):
                raise ValueError('metric window index must be a non-negative integer')
            for key in ('in_coarsest_supported_partition','repeated_registered_attack_pattern',
                        'stable_registered_bass'):
                if key in match and type(match[key]) is not bool:
                    raise ValueError('metric reduction flag must be boolean')
            if 'reading_count' in match and (type(match['reading_count'])!=int or match['reading_count']<0):
                raise ValueError('metric reading count must be a non-negative integer')
            if 'pitch_classes' in match:
                pcs=match['pitch_classes']
                if (not isinstance(pcs,list) or not pcs
                        or any(type(p)!=int or not 0<=p<=11 for p in pcs)
                        or pcs!=sorted(set(pcs))):
                    raise ValueError('metric pitch classes must be a sorted non-empty list of pitch classes 0-11')
            if 'lowest_interval' in match and match['lowest_interval'] is not None and type(match['lowest_interval']) is not int:
                raise ValueError('metric lowest interval must be an integer or null')
            for key in ('collection_root_pc','irregular_root_pc'):
                if key in match and (type(match[key])!=int or not 0<=match[key]<=11):
                    raise ValueError('metric reduction pitch class must be integer 0-11')
            for key in ('collection_template','irregular_template'):
                if match.get(key) not in (None,)+_METRIC_TEMPLATES:
                    raise ValueError('unknown metric collection template')
            if match.get('collection_reading') is not None and not isinstance(match['collection_reading'],dict):
                raise ValueError('metric collection reading must be an object')
            if match.get('irregular_mode') not in (None,)+_IRREGULAR_MODES:
                raise ValueError('unknown irregular reduction mode')
            if match.get('irregular_basis') not in (None,)+_IRREGULAR_BASES:
                raise ValueError('unknown irregular reduction basis')
            if 'irregular_registered_bass' in match and (type(match['irregular_registered_bass'])!=int
                                                          or not 0<=match['irregular_registered_bass']<=127):
                raise ValueError('irregular registered bass must be integer 0-127')
        if kind=='phrase_hierarchy':
            # Bounded to the hierarchy detector's own policy vocabulary and
            # the fields it emits per alternative. No cut is certified a
            # phrase boundary here: selection is admitted only as the
            # emitted 'not_established', references name only emitted
            # {pc, mode} pairs, and no global tonality field is admitted
            # (fields outside FIELDS are already rejected above).
            if match.get('policy') not in (None,)+_PHRASE_POLICIES:
                raise ValueError('unknown phrase hierarchy policy')
            if 'policies' in match:
                pols=match['policies']
                if (not isinstance(pols,list) or not pols
                        or any(p not in _PHRASE_POLICIES for p in pols)):
                    raise ValueError('phrase hierarchy policies must be a non-empty list of emitted policies')
            if 'alternative_id' in match and (type(match['alternative_id'])!=str
                                                or not match['alternative_id'].startswith('hierarchy:')):
                raise ValueError('phrase hierarchy alternative id must be an emitted hierarchy identifier')
            if 'unit_count' in match and (type(match['unit_count'])!=int or match['unit_count']<1):
                raise ValueError('phrase hierarchy unit count must be at least one')
            for key in ('internal_cut_ticks','boundaries_crossed_by_return_ticks'):
                if key in match:
                    ticks=match[key]
                    if (not isinstance(ticks,list)
                            or any(type(t)!=int or t<0 for t in ticks)
                            or ticks!=sorted(set(ticks))):
                        raise ValueError('phrase hierarchy cut ticks must be a sorted duplicate-free list of non-negative integers')
            for key in ('boundaries_crossed_by_return_count',
                        'different_target_interior_return_count',
                        'returns_with_interior_arrival_count'):
                if key in match and (type(match[key])!=int or match[key]<0):
                    raise ValueError('phrase hierarchy return count must be a non-negative integer')
            for key in ('refines_alternative_ids','refined_by_alternative_ids',
                        'nonnested_with_alternative_ids'):
                if key in match:
                    alt_ids=match[key]
                    if (not isinstance(alt_ids,list)
                            or any(type(x)!=str or not x.startswith('hierarchy:') for x in alt_ids)):
                        raise ValueError('phrase hierarchy alternative ids must be emitted hierarchy identifiers')
            if 'has_different_target_interior_return' in match and type(match['has_different_target_interior_return']) is not bool:
                raise ValueError('phrase hierarchy different-target flag must be boolean')
            if 'references' in match:
                refs=match['references']
                if (not isinstance(refs,list) or any(
                        not isinstance(r,dict) or set(r)!={'pc','mode'}
                        or type(r.get('pc'))!=int or not 0<=r['pc']<=11
                        or r.get('mode') not in ('major','minor') for r in refs)):
                    raise ValueError('phrase hierarchy references must be emitted pc/mode pairs')
            if match.get('selection') not in (None,'not_established'):
                raise ValueError('phrase hierarchy selection is not established by the detector')
        if kind=='plagal_unit':
            # Bounded to the plagal detector's own observed fields: mode and
            # target_pc are already validated above; start_degree is the
            # observed start reading (1 surrounding tonic, 3/6 start-degree
            # contents, or null for the isolated pair), preparation degrees
            # the observed degree-2/4 subset, preparation families the exact
            # preparation_shapes families for the anchor, and the neapolitan
            # flag only that family's presence. No cadence, phrase-boundary
            # or closure predicate is admitted (fields outside FIELDS are
            # already rejected above).
            if match.get('start_degree') not in (None,1,3,6):
                raise ValueError('unknown plagal start degree')
            if 'preparation_degrees' in match:
                degs=match['preparation_degrees']
                if (not isinstance(degs,list)
                        or any(type(d)!=int or d not in (2,4) for d in degs)
                        or degs!=sorted(set(degs))):
                    raise ValueError('plagal preparation degrees must be a sorted duplicate-free subset of 2 and 4')
            if 'preparation_families' in match:
                fams=match['preparation_families']
                if (not isinstance(fams,list) or not fams
                        or any(f not in _PLAGAL_FAMILIES for f in fams)
                        or fams!=sorted(set(fams))):
                    raise ValueError('plagal preparation families must be a sorted duplicate-free list of emitted families')
            if 'neapolitan_preparation' in match and type(match['neapolitan_preparation']) is not bool:
                raise ValueError('plagal neapolitan flag must be boolean')
            if match.get('anchor_shape') not in (None,)+_PLAGAL_ANCHOR_SHAPES:
                raise ValueError('unknown plagal anchor shape')
        allow_sub=c.get('allow_structural_substitution',False)
        if type(allow_sub)!=bool or (allow_sub and kind!='formula'):
            raise ValueError('structural substitution flag applies to formula only')
        scoped=[x for x in rows[kind] if x['span_ticks']==span]
        def basis(x):
            return ('structural_substitution' if kind=='formula' and
                    any(p.get('basis')=='structural_substitution' for p in x['positions']) else 'observed_candidate')
        def witness(x):
            w={'observation_index':x['observation_index'],'span_ticks':x['span_ticks'],
               'reading':{k:x.get(k) for k in FIELDS[kind]},'basis':basis(x)}
            if kind=='formula' and 'intervention_kind' in match:
                ik=match['intervention_kind']
                w['intervention_kind']=ik
                w['intervention_anchors']=[dict(e) for e in (x.get('intervention_anchors') or {}).get(ik,())]
            return w
        def _value_matches(x,k,v):
            if kind=='dominant_continuation' and k=='functional_evidence_status':
                if isinstance(v,str):return x.get('evidence_status')==v
                if isinstance(v,dict):
                    nested=x.get('functional_evidence_status') or {}
                    return all((nested.get(nk)==nv) for nk,nv in v.items())
            if kind=='formula' and k=='intervention_kind':
                return v in (x.get('intervention_kinds') or ())
            return x.get(k)==v
        matching=[x for x in scoped if all(_value_matches(x,k,v) for k,v in match.items())]
        def _substitution_only(x):
            # A formula whose only support is a structural substitution
            # stays substitution_only without allow_structural_substitution,
            # including when the named intervention is itself a substitution
            # mechanism (applied/edge substitution) on an otherwise
            # observed candidate. An interpolated event alone never counts
            # as a realized position: its formula positions keep their own
            # observed/substituted bases untouched here.
            if basis(x)=='structural_substitution':
                return True
            if kind=='formula' and 'intervention_kind' in match:
                ik=match['intervention_kind']
                if ik in _INTERVENTION_SUBSTITUTION_KINDS:
                    return True
            return False
        accepted=[x for x in matching if allow_sub or not _substitution_only(x)]
        if (profile!='gm1' and system=='midi_ticks') or statuses.get(_detector_for(kind)) in (None,'blocked') or kind in scope_blocked:
            status='blocked_input_or_detector'
        elif accepted:status='supported' if expect=='require' else 'avoidance_conflict'
        elif matching:status='substitution_only' if expect=='require' else 'avoidance_unresolved'
        else:status='not_demonstrated' if expect=='require' else 'not_observed_not_proven_absent'
        result.append({'id':cid,'kind':kind,'span_ticks':span,'expect':expect,'match':match,
                       'status':status,'matching_witnesses':[witness(x) for x in accepted],
                       'substitution_only_witnesses':[witness(x) for x in matching if x not in accepted],
                       'other_readings':[witness(x) for x in scoped if x not in matching]})
    return {'coordinate_system':system,'constraints':result,
            'status_counts':{s:sum(x['status']==s for x in result) for s in sorted({x['status'] for x in result})},
            'limits':['exact scoped candidate evidence only; absence is not musical impossibility',
                      'no certified function, key, style, or aesthetic score']}
