"""Contrast repeated dominant shells and their observed continuations.

Exact shells keep their historical admission. Altered dominant shells
(relative pitch classes 1, 3, 6, 8, as described by ``altered_dominant``)
are admitted under the same bass and active-class concordance contract;
their spelling hypotheses and competing natural degrees are exposed
without electing a spelling, a function or a tension resolution.
Dominant-like coattacks outside the contract are reported explicitly as
``out_of_contract`` occurrences instead of being silently classified.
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


def _line_relation(before, after, root):
    tendencies = tendency_motion(before.get('lines'), after.get('lines'), root)
    lines1, lines2 = before.get('lines'), after.get('lines')
    shift = None
    if lines1 and lines2 and lines1.keys() == lines2.keys():
        moves = {lines2[k]-v for k,v in lines1.items()}
        if len(moves)==1 and next(iter(moves)) != 0:
            shift = next(iter(moves))
    return tendencies, shift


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
        row={'anchor':a,'root_pc':root,'target_pc':target,'segment':segments[i],
             'following_anchor':following,'target_modes':[], 'deceptive_modes':[],
             'uniform_line_shift_semitones':None,'next_is_dominant':False,'tendencies':None,
             'contract_status':reading['contract_status'],'source_kind':source_kind,
             'alterations':reading['alterations'],
             'extension_intervals':reading['extension_intervals'],
             'competing_natural_degrees_present':reading['competing_natural_degrees_present'],
             'out_of_contract_reasons':reading['reasons'],
             'substitute_target_modes':[],'dominant_edge_to_following':None,
             'root_motion_delta_semitones':None}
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
                          'occurrences':group})
    return {'status':'observed','anchor_count':len(anchors),'gap_quarters':gap_quarters,'support_quarters':support_quarters,
            'outcome_counts':dict(Counter(r['outcome'] for r in rows)),
            'altered_source_count':sum(1 for r in rows if r['source_kind']=='altered'),
            'out_of_contract_count':sum(1 for r in rows if r['contract_status']=='out_of_contract'),
            'occurrences':rows,'relations':contrasts}
