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
    'constant_structure':('stacking_regime','registered_shift_semitones','background_status'),
}
KINDS={'harmonic_formula_candidate':'formula','associated_ii_path':'associated_ii',
       'extended_dominant_chain':'dominant_chain','cadential_shape':'cadential_arrival',
       'tonal_installation_comparison':'tonal_installation','composite_harmony_profile':'composite_layer',
       'constant_layer_structure':'constant_structure'}
DETECTOR={'formula':'jazz_voicing_context','associated_ii':'jazz_voicing_context',
          'dominant_chain':'jazz_voicing_context','cadential_arrival':'cadential_context',
          'tonal_installation':'tonal_context','composite_layer':'jazz_voicing_context',
          'constant_structure':'jazz_voicing_context'}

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
                 'constant_structure':'layered_harmony_scope'}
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
        matching=[x for x in scoped if all(x.get(k)==v for k,v in match.items())]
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
