"""Contrast repeated exact dominant shells and their observed continuations."""
from collections import defaultdict, Counter
from .harmonic_paths import harmonic_anchors, MAX_ANCHORS
from .tonal_relations import collection, dominant_roots, dominant_relation, tonic_modes
from .minor_context import tonic_shapes


def _frame(anchor, lookup):
    parts = defaultdict(list)
    for uid in anchor['note_ids']:
        n = lookup[uid]
        parts[(n['track'], n['channel'])].append(n['midi_key'])
    lines = {f'track:{t}:channel:{c}': v[0] for (t,c),v in parts.items() if len(v)==1}
    return {'keys':anchor['keys'], 'lines':lines if len(lines)==len(anchor['note_ids']) else None}


def _exact(anchor):
    return ({k%12 for k in anchor['keys']} == {k%12 for k in anchor['active_keys']}
            and min(anchor['active_keys'])%12==anchor['root_pc'])


def _tonic(anchor, target):
    if not _exact(anchor):
        return []
    return sorted(set(tonic_shapes(anchor,target)) |
                  set(tonic_modes(anchor['keys'],target,min(anchor['keys']))))


def _root(anchor):
    if not _exact(anchor):
        return None
    return next((r for r,q in dominant_roots(anchor['keys']) if q=='seventh' and r==anchor['root_pc']),None)


def dominant_contrasts(features, gap_quarters=4, support_quarters=32):
    ppq=features['ticks_per_quarter']
    if min(ppq,gap_quarters,support_quarters)<=0:
        raise ValueError('Positive horizons and PPQ required')
    anchors=harmonic_anchors(features,2)
    if len(anchors)>MAX_ANCHORS:
        return {'status':'blocked_anchor_budget','relations':[],'occurrences':[]}
    lookup={n['id']:n for n in features['notes']}
    roots=[_root(a) for a in anchors]
    frames=[_frame(a,lookup) for a in anchors]
    gap=gap_quarters*ppq; support=support_quarters*ppq
    segments=[]; seg=0
    for i,a in enumerate(anchors):
        if i and a['tick']-anchors[i-1]['tick']>gap:
            seg+=1
        segments.append(seg)
    rows=[]
    for i,(a,root) in enumerate(zip(anchors,roots)):
        if root is None:
            continue
        target=(root+5)%12
        following=anchors[i+1] if i+1<len(anchors) and segments[i+1]==segments[i] else None
        row={'anchor':a,'root_pc':root,'target_pc':target,'segment':segments[i],
             'following_anchor':following,'target_modes':[], 'deceptive_modes':[],
             'uniform_line_shift_semitones':None,'next_is_dominant':False,'tendencies':None}
        if following is None:
            row['outcome']='no_next_anchor_within_horizon'
        elif not _exact(following):
            row['outcome']='confounded_next_anchor'
        else:
            rel=next(e for e in dominant_relation(frames[i],frames[i+1]) if e['dominant_root_pc']==root)
            row['target_modes']=_tonic(following,target)
            row['tendencies']=rel['tendency_motion']
            row['uniform_line_shift_semitones']=rel['uniform_line_transposition_semitones']
            row['next_is_dominant']=roots[i+1] is not None
            for mode,degree,third,seventh in [('major',9,3,10),('minor',8,4,11)]:
                dest=(target+degree)%12; pcs={k%12 for k in following['keys']}
                if following['root_pc']==dest and pcs in (collection(dest,(0,third,7)),collection(dest,(0,third,7,seventh))):
                    row['deceptive_modes'].append(mode)
            if row['target_modes']:
                row['outcome']='target_arrival'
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
        known=[r for r in group if r['outcome'] not in ('no_next_anchor_within_horizon','confounded_next_anchor')]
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
            'outcome_counts':dict(Counter(r['outcome'] for r in rows)), 'occurrences':rows,'relations':contrasts}
