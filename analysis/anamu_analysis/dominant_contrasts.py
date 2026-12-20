"""Contrast repeated dominant shells and their observed continuations.

Exact shells keep their historical admission. Altered dominant shells
(relative pitch classes 1, 3, 6, 8, as described by ``altered_dominant``)
are admitted under the same bass and active-class concordance contract;
their spelling hypotheses and competing natural degrees are exposed
without electing a spelling, a function or a tension resolution.
Dominant-like coattacks outside the contract are reported explicitly as
``out_of_contract`` occurrences instead of being silently classified.
Beyond the immediate next anchor, an admitted occurrence may also walk a
bounded prolongation through intervening admitted dominant anchors: every
onset gap stays within the horizon and every step reuses ``dominant_edge``
(ordinary descending fifth or tritone substitute). The walk stops at the
first inadmissible gap, the first non-dominant intermediate, a changed
target with no such edge, or the first compatible arrival. A successful
walk is reported separately from the immediate outcome as a deferred
terminal arrival listing every edge; an interrupted walk fabricates no
arrival and leaves the immediate outcome unchanged. Neither outcome is a
modulation, established-center or functional verdict.
Beyond pairs, contiguous runs of at least three admitted dominant shells
(exact or altered) whose every consecutive step shares the same complete
singleton-partition correspondence and one non-zero uniform line shift are
aggregated as a geometric ``uniform_translation_dominant_sequence`` listing
each per-step shift; gaps stay within the horizon. Steps already claimed by
a target, substitute or target-dominant outcome, by a ``dominant_edge`` or
by a deferred prolongation keep that priority and break the run, so
descending-fifth chains are not reported here; a broken correspondence, a
zero or non-uniform shift, a non-admitted intermediate or a gap beyond the
horizon likewise ends the run without fictitious extension. The sequence
asserts no planing intention, perceived colour, absent function or constant
structure beyond the reported steps.
Every occurrence additionally carries a structured functional-evidence
status (``function_status``, ``tonal_function_established=false``,
``evidence_status`` and ``functional_evidence_status``), aligned with the
layered-harmony motif: it separates continuations supported by a direct
reference arrival in the same segment (immediate or deferred), deceptive
shapes whose mode is supported by such a reference, observed continuations
whose own continuation reaches no target arrival in the segment, and
explicit abstentions when no next anchor is observable within the horizon
or the next anchor is confounded. Prior/later reference arrivals are
retained separately and do not by themselves reclassify a non-arriving
observed continuation. The status describes available evidence only; it
asserts no absent function, perceived colour, cadence or centre, and
abstentions are excluded from contrast outcome counts.
"""
from collections import defaultdict, Counter
from .harmonic_paths import harmonic_anchors, MAX_ANCHORS, dominant_edge
from .tonal_relations import collection, dominant_roots, dominant_relation, tonic_modes, tendency_motion
from .minor_context import tonic_shapes
from .altered_dominant import ALTERATIONS, alteration_description
from .jazz_voicings import chord_candidates

NATURAL_DEGREES = (2, 4, 7, 9)


def _frame(anchor, lookup):
    parts = defaultdict(list)
    for uid in anchor['note_ids']:
        n = lookup[uid]
        parts[(n['track'], n['channel'])].append(n['midi_key'])
    lines = {f'track:{t}:channel:{c}': v[0] for (t,c),v in parts.items() if len(v)==1}
    return {'keys':anchor['keys'], 'lines':lines if len(lines)==len(anchor['note_ids']) else None}


def _concordant(anchor):
    return ({k%12 for k in anchor['keys']} == {k%12 for k in anchor['active_keys']}
            and min(anchor['active_keys'])%12==anchor['root_pc'])


def _exact(anchor):
    return _concordant(anchor)


def _tonic(anchor, target):
    if not _exact(anchor):
        return []
    return sorted(set(tonic_shapes(anchor,target)) |
                  set(tonic_modes(anchor['keys'],target,min(anchor['keys']))))


def _root(anchor):
    if not _exact(anchor):
        return None
    return next((r for r,q in dominant_roots(anchor['keys']) if q=='seventh' and r==anchor['root_pc']),None)


def _naturals(root, keys):
    relative = {(key-root)%12 for key in keys}
    return [degree for degree in NATURAL_DEGREES if degree in relative]


def _descriptions(root, extension_intervals, keys):
    descriptions = []
    naturals = _naturals(root, keys)
    for relative_pc in sorted(set(extension_intervals) & ALTERATIONS.keys()):
        description = alteration_description(root, relative_pc, keys)
        if description is not None:
            descriptions.append(dict(description,
                                     competing_natural_degrees_present=list(naturals),
                                     spelling_elected=False))
    return descriptions, naturals


def _source_reading(anchor):
    """Classify one coattack anchor once; never elect competing readings."""
    concordant = _concordant(anchor)
    exact_root = _root(anchor)
    if exact_root is not None:
        return {'kind':'exact','root_pc':exact_root,'alterations':[],
                'extension_intervals':[],'competing_natural_degrees_present':_naturals(exact_root,anchor['keys']),
                'contract_status':'admitted_exact','reasons':[]}
    candidates = [c for c in anchor.get('coattack_candidates',[])
                  if c['quality']=='dominant7' and c['root_pc']==anchor['root_pc']]
    if candidates:
        candidate = candidates[0]
        root = candidate['root_pc']
        extension_intervals = sorted(candidate['extension_intervals'])
        descriptions, naturals = _descriptions(root, extension_intervals, anchor['keys'])
        outside = sorted(set(extension_intervals) - set(ALTERATIONS) - {2, 9})
        alterations = sorted(set(extension_intervals) & ALTERATIONS.keys())
        reasons = []
        if not concordant:
            reasons.append('active_classes_discordant')
        if outside:
            reasons.append('extension_outside_alteration_contract:'
                           + ','.join(str(pc) for pc in outside))
        if not alterations and concordant and not outside:
            reasons.append('extension_without_admitted_alteration')
        if reasons:
            return {'kind':'out_of_contract','root_pc':root,'alterations':descriptions,
                    'extension_intervals':extension_intervals,
                    'competing_natural_degrees_present':naturals,
                    'contract_status':'out_of_contract','reasons':reasons,
                    'outside_extension_intervals':outside}
        return {'kind':'altered','root_pc':root,'alterations':descriptions,
                'extension_intervals':extension_intervals,
                'competing_natural_degrees_present':naturals,
                'contract_status':'admitted_altered','reasons':[]}
    nonfundamental = [c for c in chord_candidates(anchor['keys'])
                      if c['quality']=='dominant7' and c['root_present'] and not c['bass_is_root']]
    if nonfundamental:
        reasons = ['bass_not_fundamental']
        if not concordant:
            reasons.append('active_classes_discordant')
        return {'kind':'out_of_contract','root_pc':anchor['root_pc'],'alterations':[],
                'extension_intervals':sorted({iv for c in nonfundamental for iv in c['extension_intervals']}),
                'competing_natural_degrees_present':_naturals(anchor['root_pc'],anchor['keys']),
                'contract_status':'out_of_contract','reasons':reasons,
                'candidate_roots':[{'root_pc':c['root_pc'],
                                    'extension_intervals':sorted(c['extension_intervals'])}
                                   for c in nonfundamental]}
    return None


def _prolongation_walk(start, start_row, anchors, roots, segments, gap, rows_by_anchor):
    """Walk admitted dominants to the first compatible arrival, or interrupt.

    Every step reuses ``dominant_edge``; every intermediate anchor must be
    an admitted dominant (exact or altered). The immediate outcome of the
    starting occurrence is never rewritten: a success is returned as a
    separate deferred terminal arrival with every edge retained, and an
    interruption returns no arrival at all.
    """
    edges = []
    current = start
    while True:
        following = current + 1
        if following >= len(anchors):
            return None, {'reason': 'no_next_anchor_within_horizon',
                          'at_anchor_index': current,
                          'at_tick': anchors[current]['tick'],
                          'completed_dominant_edges': len(edges)}
        if segments[following] != segments[current] or anchors[following]['tick'] - anchors[current]['tick'] > gap:
            return None, {'reason': 'gap_exceeds_horizon',
                          'at_anchor_index': following,
                          'at_tick': anchors[following]['tick'],
                          'completed_dominant_edges': len(edges)}
        edge = dominant_edge(anchors[current], anchors[following])
        if edge is None:
            return None, {'reason': 'target_changed_or_no_dominant_edge',
                          'at_anchor_index': following,
                          'at_tick': anchors[following]['tick'],
                          'completed_dominant_edges': len(edges)}
        current_row = rows_by_anchor.get(current)
        if current_row is not None and current_row['outcome'] in ('target_arrival', 'tritone_substitute_arrival_candidate'):
            edges.append(edge)
            modes = (current_row['target_modes'] if current_row['outcome'] == 'target_arrival'
                     else current_row['substitute_target_modes'])
            deferred = {'status': 'deferred_terminal_arrival',
                        'outcome': ('deferred_target_arrival' if current_row['outcome'] == 'target_arrival'
                                    else 'deferred_tritone_substitute_arrival_candidate'),
                        'source_tick': anchors[start]['tick'],
                        'source_root_pc': start_row['root_pc'],
                        'initial_target_pc': start_row['target_pc'],
                        'immediate_outcome': start_row['outcome'],
                        'terminal_source_tick': anchors[current]['tick'],
                        'terminal_source_root_pc': roots[current],
                        'terminal_target_pc': anchors[following]['root_pc'],
                        'terminal_relation': edge['relation'],
                        'arrival_tick': anchors[following]['tick'],
                        'arrival_anchor': anchors[following],
                        'arrival_modes': list(modes),
                        'intermediate_ticks': [anchors[k]['tick'] for k in range(start + 1, following)],
                        'intermediate_root_pcs': [roots[k] for k in range(start + 1, following)],
                        'edge_count': len(edges),
                        'edges': list(edges)}
            return deferred, None
        if roots[following] is None:
            return None, {'reason': 'non_dominant_intermediate',
                          'at_anchor_index': following,
                          'at_tick': anchors[following]['tick'],
                          'completed_dominant_edges': len(edges)}
        edges.append(edge)
        current = following


def _line_relation(before, after, root):
    tendencies = tendency_motion(before.get('lines'), after.get('lines'), root)
    lines1, lines2 = before.get('lines'), after.get('lines')
    shift = None
    if lines1 and lines2 and lines1.keys() == lines2.keys():
        moves = {lines2[k]-v for k,v in lines1.items()}
        if len(moves)==1 and next(iter(moves)) != 0:
            shift = next(iter(moves))
    return tendencies, shift


def _planing_step(row, following_row, frames):
    """One eligible uniform step, or the reason the run ends here.

    Eligible only when the step outcome is already the observed parallel
    shape (so no target, substitute or target-dominant reading has taken
    priority), the following anchor is itself an admitted dominant, no
    ``dominant_edge`` and no deferred prolongation claims the step, and the
    complete singleton-partition correspondence moves uniformly by a
    non-zero shift. Any other configuration ends the run: it is never
    joined fictitiously into a longer sequence.
    """
    if following_row is None:
        return None, 'following_anchor_not_admitted_dominant'
    if row['outcome'] == 'no_next_anchor_within_horizon':
        return None, 'gap_beyond_horizon'
    if row['outcome'] != 'parallel_dominant_shape':
        return None, 'step_claimed_by_prior_dominant_outcome'
    if row['contract_status'] == 'out_of_contract' or following_row['contract_status'] == 'out_of_contract':
        return None, 'step_involves_out_of_contract_occurrence'
    shift = row['uniform_line_shift_semitones']
    if shift is None or shift == 0:
        before, after = frames[row['anchor_index']], frames[following_row['anchor_index']]
        lines1, lines2 = before.get('lines'), after.get('lines')
        if not lines1 or not lines2 or lines1.keys() != lines2.keys():
            return None, 'singleton_partition_correspondence_broken'
        return None, 'zero_or_nonuniform_line_shift'
    if row['dominant_edge_to_following'] is not None or row['deferred_arrival'] is not None:
        return None, 'step_claimed_by_dominant_edge_or_prolongation'
    return shift, None


def _uniform_translation_sequences(rows_by_anchor, frames):
    """Maximal contiguous runs of >=3 admitted dominant shells.

    Every step inside a run presents the same complete singleton-partition
    correspondence and a non-zero uniform shift; the run ends without
    fictitious extension at the first broken correspondence, zero or
    non-uniform shift, out-of-contract or non-dominant intermediate, gap
    beyond the horizon, or step claimed by a higher-priority dominant
    reading (target, substitute, target-dominant continuation,
    ``dominant_edge`` or deferred prolongation — descending-fifth chains
    therefore never enter a run). Per-step shifts are listed; no constant
    structure beyond the reported steps is asserted.
    """
    sequences = []
    current = []
    current_shifts = []
    last_index = None
    for index in sorted(rows_by_anchor):
        row = rows_by_anchor[index]
        if not current:
            current, current_shifts, last_index = [row], [], index
            continue
        previous = rows_by_anchor[last_index]
        shift, _reason = _planing_step(previous, row, frames)
        if shift is None:
            if len(current) >= 3:
                sequences.append((current, current_shifts))
            current, current_shifts, last_index = [row], [], index
            continue
        current.append(row)
        current_shifts.append(shift)
        last_index = index
    if len(current) >= 3:
        sequences.append((current, current_shifts))
    result = []
    for group, shifts in sequences:
        result.append({
            'kind': 'uniform_translation_dominant_sequence',
            'occurrence_count': len(group),
            'step_count': len(shifts),
            'uniform_line_shift_semitones_per_step': list(shifts),
            'root_pcs': [r['root_pc'] for r in group],
            'source_kinds': [r['source_kind'] for r in group],
            'source_ticks': [r['anchor']['tick'] for r in group],
            'anchor_indices': [r['anchor_index'] for r in group],
            'keys': [list(r['anchor']['keys']) for r in group],
            'span_ticks': [group[0]['anchor']['tick'], group[-1]['anchor']['tick']],
            'function_status': 'not_established',
            'tonal_function_established': False,
            'functional_evidence_status_counts': dict(Counter(r['evidence_status'] for r in group)),
            'functional_evidence_by_occurrence': [{'anchor_tick': r['anchor']['tick'],
                                                  'source_kind': r['source_kind'],
                                                  'outcome': r['outcome'],
                                                  'evidence_status': r['evidence_status'],
                                                  'is_abstention': r['functional_evidence_status']['is_abstention']}
                                                 for r in group],
            'abstention_count': sum(1 for r in group if r['functional_evidence_status']['is_abstention']),
            'occurrences': group,
        })
    return result


def _functional_evidence(row):
    """Structured evidence status for one occurrence; evidence only.

    ``evidence_status`` classifies the evidence for this occurrence's own
    observed continuation (immediate, deferred or substitute), in its
    gap-delimited segment. A prior/later direct reference arrival in the
    segment is retained in ``prior_target_support`` /
    ``later_target_support`` whether or not it reclassifies the occurrence:
    it supports a deceptive mode, or a substitute arrival, but it does not
    turn a non-arriving observed continuation (for example a uniform
    translation step) into a supported arrival. Abstentions cover the
    censored cases -- no next anchor within the horizon, a confounded next
    anchor, or an out-of-contract shell -- and are distinct from an
    observed continuation without target-arrival support. Nothing here
    asserts an absent function, a centre, a cadence or a perceived colour.
    """
    deferred = row['deferred_arrival']
    deferred_outcome = row['deferred_outcome']
    has_segment_reference = (row['prior_target_support'] is not None
                             or row['later_target_support'] is not None)
    abstention_reason = None
    if row['contract_status'] == 'out_of_contract':
        evidence_status = 'abstention_out_of_contract_not_classified'
        abstention_reason = 'out_of_contract'
        basis = 'out_of_contract_shell_not_classified'
        is_abstention = True
    elif row['outcome'] in ('no_next_anchor_within_horizon', 'confounded_next_anchor'):
        evidence_status = 'not_observable_within_horizon_abstention'
        abstention_reason = row['outcome']
        basis = row['outcome']
        is_abstention = True
    elif row['outcome'] == 'deceptive_shape_candidate' and row['deceptive_mode_support']:
        evidence_status = 'deceptive_with_supported_mode'
        basis = 'deceptive_shape_mode_present_in_segment_reference_arrival_modes'
        is_abstention = False
    elif row['outcome'] == 'target_arrival':
        evidence_status = 'supported_by_direct_reference_arrival_in_segment'
        basis = 'direct_target_arrival_observed_for_this_occurrence'
        is_abstention = False
    elif deferred_outcome == 'deferred_target_arrival':
        evidence_status = 'supported_by_direct_reference_arrival_in_segment'
        basis = 'deferred_terminal_target_arrival_observed_for_this_occurrence'
        is_abstention = False
    elif row['outcome'] == 'tritone_substitute_arrival_candidate' or deferred_outcome == 'deferred_tritone_substitute_arrival_candidate':
        if has_segment_reference:
            evidence_status = 'supported_by_direct_reference_arrival_in_segment'
            basis = 'substitute_arrival_with_segment_reference_arrival_for_ordinary_target'
        else:
            evidence_status = 'observed_continuation_without_segment_target_support'
            basis = 'substitute_arrival_without_segment_reference_support_for_ordinary_target'
        is_abstention = False
    else:
        evidence_status = 'observed_continuation_without_segment_target_support'
        basis = 'observed_continuation_without_own_target_or_deferred_target_arrival'
        is_abstention = False
    return {'function_status': 'not_established',
            'tonal_function_established': False,
            'evidence_status': evidence_status,
            'segment': row['segment'],
            'target_pc': row['target_pc'],
            'is_abstention': is_abstention,
            'abstention_reason': abstention_reason,
            'excluded_from_contrast_outcome_counts': bool(is_abstention),
            'prior_target_support': row['prior_target_support'],
            'later_target_support': row['later_target_support'],
            'deceptive_mode_support': list(row['deceptive_mode_support']),
            'deferred_outcome': deferred_outcome,
            'deferred_arrival_tick': deferred['arrival_tick'] if deferred else None,
            'substitute_target_modes': list(row['substitute_target_modes']),
            'basis': basis}


def dominant_contrasts(features, gap_quarters=4, support_quarters=32):
    ppq=features['ticks_per_quarter']
    if min(ppq,gap_quarters,support_quarters)<=0:
        raise ValueError('Positive horizons and PPQ required')
    anchors=harmonic_anchors(features,2)
    if len(anchors)>MAX_ANCHORS:
        return {'status':'blocked_anchor_budget','relations':[],'occurrences':[]}
    lookup={n['id']:n for n in features['notes']}
    readings=[_source_reading(a) for a in anchors]
    roots=[r['root_pc'] if r is not None and r['contract_status']!='out_of_contract' else None for r in readings]
    frames=[_frame(a,lookup) for a in anchors]
    gap=gap_quarters*ppq; support=support_quarters*ppq
    segments=[]; seg=0
    for i,a in enumerate(anchors):
        if i and a['tick']-anchors[i-1]['tick']>gap:
            seg+=1
        segments.append(seg)
    rows=[]
    for i,(a,reading) in enumerate(zip(anchors,readings)):
        if reading is None:
            continue
        root=reading['root_pc']
        target=(root+5)%12
        following=anchors[i+1] if i+1<len(anchors) and segments[i+1]==segments[i] else None
        source_kind=('exact' if reading['contract_status']=='admitted_exact'
                     else 'altered' if reading['contract_status']=='admitted_altered'
                     else 'out_of_contract')
        row={'anchor':a,'anchor_index':i,'root_pc':root,'target_pc':target,'segment':segments[i],
             'following_anchor':following,'target_modes':[], 'deceptive_modes':[],
             'uniform_line_shift_semitones':None,'next_is_dominant':False,'tendencies':None,
             'contract_status':reading['contract_status'],'source_kind':source_kind,
             'alterations':reading['alterations'],
             'extension_intervals':reading['extension_intervals'],
             'competing_natural_degrees_present':reading['competing_natural_degrees_present'],
             'out_of_contract_reasons':reading['reasons'],
             'substitute_target_modes':[],'dominant_edge_to_following':None,
             'root_motion_delta_semitones':None,
             'deferred_outcome':None,'deferred_arrival':None,'prolongation_edges':[],
             'prolongation_status':None,'prolongation_interruption':None}
        if reading.get('outside_extension_intervals'):
            row['outside_extension_intervals']=reading['outside_extension_intervals']
        if reading.get('candidate_roots') is not None:
            row['candidate_roots']=reading['candidate_roots']
        if source_kind=='altered':
            row['spelling_elected']=False
            row['natural_degree_replacement_decided']=False
        if reading['contract_status']=='out_of_contract':
            row['outcome']='out_of_contract'
            rows.append(row)
            continue
        if following is None:
            row['outcome']='no_next_anchor_within_horizon'
        elif not _exact(following):
            row['outcome']='confounded_next_anchor'
        else:
            if source_kind=='exact':
                rel=next(e for e in dominant_relation(frames[i],frames[i+1]) if e['dominant_root_pc']==root)
                row['tendencies']=rel['tendency_motion']
                row['uniform_line_shift_semitones']=rel['uniform_line_transposition_semitones']
            else:
                tendencies, shift = _line_relation(frames[i], frames[i+1], root)
                row['tendencies']=tendencies
                row['uniform_line_shift_semitones']=shift
            row['target_modes']=_tonic(following,target)
            substitute_target=(root+11)%12
            if following['root_pc']==substitute_target:
                row['substitute_target_modes']=_tonic(following,substitute_target)
            row['dominant_edge_to_following']=dominant_edge(a,following)
            row['root_motion_delta_semitones']=(following['root_pc']-root)%12
            row['next_is_dominant']=roots[i+1] is not None
            for mode,degree,third,seventh in [('major',9,3,10),('minor',8,4,11)]:
                dest=(target+degree)%12; pcs={k%12 for k in following['keys']}
                if following['root_pc']==dest and pcs in (collection(dest,(0,third,7)),collection(dest,(0,third,7,seventh))):
                    row['deceptive_modes'].append(mode)
            if row['target_modes']:
                row['outcome']='target_arrival'
            elif row['substitute_target_modes']:
                row['outcome']='tritone_substitute_arrival_candidate'
            elif roots[i+1]==target:
                row['outcome']='target_dominant_continuation'
            elif row['deceptive_modes']:
                row['outcome']='deceptive_shape_candidate'
            elif roots[i+1] is not None and row['uniform_line_shift_semitones'] is not None:
                row['outcome']='parallel_dominant_shape'
            else:
                row['outcome']='other_observed_destination'
        rows.append(row)
    rows_by_anchor = {row['anchor_index']: row for row in rows}
    for row in rows:
        if row['contract_status'] == 'out_of_contract':
            row['prolongation_status'] = 'not_attempted_out_of_contract'
            continue
        if row['outcome'] in ('target_arrival', 'tritone_substitute_arrival_candidate'):
            row['prolongation_status'] = 'immediate_arrival_no_deferred_prolongation'
            continue
        if row['outcome'] in ('no_next_anchor_within_horizon', 'confounded_next_anchor'):
            row['prolongation_status'] = 'interrupted'
            row['prolongation_interruption'] = {'reason': row['outcome'],
                                                'at_anchor_index': row['anchor_index'],
                                                'at_tick': row['anchor']['tick'],
                                                'completed_dominant_edges': 0}
            continue
        deferred, interruption = _prolongation_walk(
            row['anchor_index'], row, anchors, roots, segments, gap, rows_by_anchor)
        if deferred is not None:
            row['deferred_outcome'] = deferred['outcome']
            row['deferred_arrival'] = deferred
            row['prolongation_edges'] = deferred['edges']
            row['prolongation_status'] = 'deferred_terminal_arrival'
        else:
            row['prolongation_status'] = 'interrupted'
            row['prolongation_interruption'] = interruption
    # Only observed direct arrivals support a reference; segment breaks prevent
    # borrowing the preceding variant's center through a long silent boundary.
    direct=defaultdict(list)
    for row in rows:
        if row['outcome']=='target_arrival':
            direct[(row['segment'],row['target_pc'])].append(row)
    by_identity=defaultdict(list)
    for row in rows:
        if row['contract_status']=='out_of_contract':
            row['prior_target_support']=None
            row['later_target_support']=None
            row['deceptive_mode_support']=[]
            evidence=_functional_evidence(row)
            row['function_status']=evidence['function_status']
            row['tonal_function_established']=evidence['tonal_function_established']
            row['evidence_status']=evidence['evidence_status']
            row['functional_evidence_status']=evidence
            continue
        t=row['anchor']['tick']
        candidates=direct[(row['segment'],row['target_pc'])]
        # Exclude the occurrence itself; keep nearest prior and later evidence.
        prior=[r for r in candidates if 0<t-r['anchor']['tick']<=support]
        later=[r for r in candidates if 0<r['anchor']['tick']-t<=support]
        def proof(r):
            return {'source_tick':r['anchor']['tick'],'arrival_tick':r['following_anchor']['tick'],
                    'modes':r['target_modes'],'source_note_ids':r['anchor']['note_ids'],
                    'arrival_note_ids':r['following_anchor']['note_ids']}
        row['prior_target_support']=proof(prior[-1]) if prior else None
        row['later_target_support']=proof(later[0]) if later else None
        row['deceptive_mode_support']=sorted(set(row['deceptive_modes']) &
            {m for r in (row['prior_target_support'],row['later_target_support']) if r for m in r['modes']})
        evidence=_functional_evidence(row)
        row['function_status']=evidence['function_status']
        row['tonal_function_established']=evidence['tonal_function_established']
        row['evidence_status']=evidence['evidence_status']
        row['functional_evidence_status']=evidence
        by_identity[(row['root_pc'],tuple(sorted({k%12 for k in row['anchor']['keys']})))].append(row)
    contrasts=[]
    for (root,pcs),group in sorted(by_identity.items()):
        known=[r for r in group if r['outcome'] not in ('no_next_anchor_within_horizon','confounded_next_anchor')
               and r['contract_status']!='out_of_contract']
        outcomes=Counter(r['outcome'] for r in known)
        if len(outcomes)<2:
            continue
        registered=defaultdict(set)
        for r in known:
            registered[tuple(r['anchor']['keys'])].add(r['outcome'])
        contrasts.append({'kind':'repeated_dominant_contrast','root_pc':root,'pitch_classes':list(pcs),
                          'span_ticks':[group[0]['anchor']['tick'],max((r['following_anchor'] or r['anchor'])['tick'] for r in group)],
                          'outcomes':dict(outcomes),'registered_shapes_with_different_outcomes':[list(k) for k,v in registered.items() if len(v)>1],
                          'function_status':'not_established','tonal_function_established':False,
                          'functional_evidence_status_counts':dict(Counter(r['evidence_status'] for r in group)),
                          'functional_evidence_by_occurrence':[{'anchor_tick':r['anchor']['tick'],
                                                                'source_kind':r['source_kind'],
                                                                'outcome':r['outcome'],
                                                                'evidence_status':r['evidence_status'],
                                                                'is_abstention':r['functional_evidence_status']['is_abstention']}
                                                               for r in group],
                          'abstention_count':sum(1 for r in group if r['functional_evidence_status']['is_abstention']),
                          'occurrences':group})
    sequences = _uniform_translation_sequences(rows_by_anchor, frames)
    for sequence in sequences:
        for row in sequence['occurrences']:
            row.setdefault('uniform_translation_sequence_kinds', []).append(sequence['kind'])
    return {'status':'observed','anchor_count':len(anchors),'gap_quarters':gap_quarters,'support_quarters':support_quarters,
            'outcome_counts':dict(Counter(r['outcome'] for r in rows)),
            'altered_source_count':sum(1 for r in rows if r['source_kind']=='altered'),
            'out_of_contract_count':sum(1 for r in rows if r['contract_status']=='out_of_contract'),
            'deferred_arrival_count':sum(1 for r in rows if r['deferred_arrival'] is not None),
            'prolongation_interrupted_count':sum(1 for r in rows if r['prolongation_status']=='interrupted'),
            'uniform_translation_sequence_count':len(sequences),
            'functional_evidence_status_counts':dict(Counter(r['evidence_status'] for r in rows)),
            'abstention_count':sum(1 for r in rows if r['functional_evidence_status']['is_abstention']),
            'occurrences':rows,'relations':contrasts,'sequences':sequences}
