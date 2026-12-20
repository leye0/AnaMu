"""Evaluate explicit harmonic intentions with the existing analysis evidence.

No new theory rules, generation, or scalar aesthetic ranking. A missing
witness is not a refutation, and a matching structural slot is not a literal
degree. Coordinates are MIDI ticks on the supplied realization.
"""
from .harmonic_syntax import FORMULAS

FIELDS={
    'formula':('name','tonic_pc','mode','terminal'),
    'associated_ii':('target_pc','dominant_relation','destination_status'),
    'dominant_chain':('target_pc','dominant_count'),
    'cadential_arrival':('candidate_tonic_pc','dominant_quality','mode','relation'),
    'tonal_installation':('continuation_evidence','reference_pc','destination_pc','reference_mode','destination_mode'),
    'composite_layer':('basis','kind','single_chord_model_status','has_layer_continuation'),
    'persistent_support':('support_midi_key','support_type','support_event_count',
                          'source_track','source_channel','register_role','other_collection_count'),
    'constant_structure':('stacking_regime','registered_shift_semitones','background_status'),
    'dominant_continuation':('root_pc','target_pc','outcome','evidence_status','functional_evidence_status'),
}
KINDS={'harmonic_formula_candidate':'formula','associated_ii_path':'associated_ii',
       'extended_dominant_chain':'dominant_chain','cadential_shape':'cadential_arrival',
       'tonal_installation_comparison':'tonal_installation','composite_harmony_profile':'composite_layer',
       'persistent_bass_support':'persistent_support','persistent_interior_support':'persistent_support',
       'constant_layer_structure':'constant_structure',
       'dominant_context_occurrence':'dominant_continuation'}
DETECTOR={'formula':'jazz_voicing_context','associated_ii':'jazz_voicing_context',
          'dominant_chain':'jazz_voicing_context','cadential_arrival':'cadential_context',
          'tonal_installation':'tonal_context','composite_layer':'jazz_voicing_context',
          'persistent_support':'contrapuntal_context',
          'constant_structure':'jazz_voicing_context',
          'dominant_continuation':'jazz_voicing_context'}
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
    """An ordered set of explicit required/avoided observations, scoped by ticks."""
    constraints=spec.get('constraints')
    if not isinstance(constraints,list) or not 1<=len(constraints)<=64:
        raise ValueError('harmonic intent requires 1–64 constraints')
    if spec.get('coordinate_system')!='midi_ticks':
        raise ValueError('harmonic intent requires explicit midi_ticks coordinates')
    rows={k:[] for k in FIELDS}
    for i,o in enumerate(observations):
        k=KINDS.get(o['kind'])
        if k and o['detector']==DETECTOR[k]:rows[k].extend(_extract(o,i))
    statuses={x['id']:x['status'] for x in execution}
    scope_kinds={'formula':'harmonic_syntax_scope','associated_ii':'harmonic_path_scope','dominant_chain':'harmonic_path_scope',
                 'constant_structure':'layered_harmony_scope','dominant_continuation':'dominant_contrast_scope'}
    scope_blocked={k for k,v in scope_kinds.items() if any(o['kind']==v and o['observed'].get('status')!='observed' for o in observations)}
    # A composite profile that stopped on its partition budget is partial
    # evidence: the affected constraints are blocked, never not_demonstrated.
    # Other non-observed budgets (note/slice/pair) abort the detector outright;
    # the blocked detector status above already covers them.
    composite_blocked=any(o['kind']=='composite_harmony_profile' and o['detector']=='jazz_voicing_context'
                          and (o['observed'].get('coordinate_system')=='midi_ticks'
                               and o['observed'].get('status')=='partial_partition_budget')
                          for o in observations)
    if composite_blocked:scope_blocked.add('composite_layer')
    result=[];ids=set()
    for c in constraints:
        cid=c['id'];kind=c['kind'];span=c['span_ticks'];expect=c['expect']
        if not isinstance(cid,str) or not cid or cid in ids or kind not in FIELDS:
            raise ValueError('invalid or duplicate harmonic intent identifier/kind')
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
        allow_sub=c.get('allow_structural_substitution',False)
        if type(allow_sub)!=bool or (allow_sub and kind!='formula'):
            raise ValueError('structural substitution flag applies to formula only')
        scoped=[x for x in rows[kind] if x['span_ticks']==span]
        def basis(x):
            return ('structural_substitution' if kind=='formula' and
                    any(p['basis']=='structural_substitution' for p in x['positions']) else 'observed_candidate')
        def witness(x):
            return {'observation_index':x['observation_index'],'span_ticks':x['span_ticks'],
                    'reading':{k:x.get(k) for k in FIELDS[kind]},'basis':basis(x)}
        def _value_matches(x,k,v):
            if kind=='dominant_continuation' and k=='functional_evidence_status':
                if isinstance(v,str):return x.get('evidence_status')==v
                if isinstance(v,dict):
                    nested=x.get('functional_evidence_status') or {}
                    return all((nested.get(nk)==nv) for nk,nv in v.items())
            return x.get(k)==v
        matching=[x for x in scoped if all(_value_matches(x,k,v) for k,v in match.items())]
        accepted=[x for x in matching if allow_sub or basis(x)!='structural_substitution']
        if profile!='gm1' or statuses.get(DETECTOR[kind]) in (None,'blocked') or kind in scope_blocked:
            status='blocked_input_or_detector'
        elif accepted:status='supported' if expect=='require' else 'avoidance_conflict'
        elif matching:status='substitution_only' if expect=='require' else 'avoidance_unresolved'
        else:status='not_demonstrated' if expect=='require' else 'not_observed_not_proven_absent'
        result.append({'id':cid,'kind':kind,'span_ticks':span,'expect':expect,'match':match,
                       'status':status,'matching_witnesses':[witness(x) for x in accepted],
                       'substitution_only_witnesses':[witness(x) for x in matching if x not in accepted],
                       'other_readings':[witness(x) for x in scoped if x not in matching]})
    return {'coordinate_system':'midi_ticks','constraints':result,
            'status_counts':{s:sum(x['status']==s for x in result) for s in sorted({x['status'] for x in result})},
            'limits':['exact scoped candidate evidence only; absence is not musical impossibility',
                      'no certified function, key, style, or aesthetic score']}
