"""Attack layout, command contrasts and explicitly declared execution constraints.

No MIDI track is assumed to be a person; no note-off is an acoustic decay.
"""
from collections import Counter, defaultdict
from fractions import Fraction
from bisect import bisect_left


def source_layer(n):
    return f"track:{n['track']}:channel:{n['channel']}"


def measure_grid(features):
    """Explicit integral PPQ measure windows, including a marked partial tail."""
    meters = defaultdict(set)
    for r in features['time_signature_events']:
        meters[r['tick']].add((r['numerator'],r['denominator']))
    if any(len(v)!=1 for v in meters.values()):
        return []
    spans=[]
    starts=sorted(meters)
    for i,start in enumerate(starts):
        end=starts[i+1] if i+1<len(starts) else features['end_tick']
        num,den=next(iter(meters[start]))
        length=Fraction(4*num*features['ticks_per_quarter'],den)
        if length<=0 or length.denominator!=1:
            continue
        for a in range(start,end,int(length)):
            spans.append({'span_ticks':[a,min(end,a+int(length))],'signature':[num,den],
                          'partial':a+length>end})
    return spans


def attack_layout(notes, start, end, gates=False):
    groups=defaultdict(list)
    for n in notes:
        if start<=n['onset_tick']<end:
            groups[n['onset_tick']-start].append(n)
    rows=[]
    for t,ns in sorted(groups.items()):
        events=[{'id':n['id'],'layer':source_layer(n),'key':n['midi_key'],'velocity':n['velocity'],
                 'gate_ticks':n['key_duration_ticks'] if gates else None} for n in ns]
        rows.append({'relative_tick':t,'events':events,'keys':sorted({e['key'] for e in events}),
                     'layers':sorted({e['layer'] for e in events})})
    events=[e for row in rows for e in row['events']]
    return {'span_ticks':[start,end],'attack_count':len(events),'distinct_dates':len(rows),
            'simultaneous_dates':sum(len(r['events'])>1 for r in rows),
            'key_counts':sorted(Counter(e['key'] for e in events).items()),
            'layer_counts':sorted(Counter(e['layer'] for e in events).items()),
            'multiplicity_histogram':sorted(Counter(len(r['events']) for r in rows).items()),
            'gates_available':gates,'attack_groups':rows}


def compare_layouts(a,b):
    """Equality of multivalued commands on independent axes; no voice matching."""
    def counter(row,fields):
        return Counter(tuple(g['relative_tick'] if k=='tick' else e[k] for k in fields)
                       for g in row['attack_groups'] for e in g['events'])
    av=('tick','key','velocity')
    timing=counter(a,('tick','velocity'))==counter(b,('tick','velocity'))
    keyed=counter(a,av)==counter(b,av)
    assignment=counter(a,av+('layer',))==counter(b,av+('layer',))
    gate_equal=(counter(a,av+('gate_ticks',))==counter(b,av+('gate_ticks',))
                if a['gates_available'] and b['gates_available'] and keyed else None)
    changed=[]
    if keyed and not assignment:
        for group in sorted(counter(a,av)):
            t,key,v=group
            old=[e for g in a['attack_groups'] if g['relative_tick']==t for e in g['events'] if (e['key'],e['velocity'])==(key,v)]
            new=[e for g in b['attack_groups'] if g['relative_tick']==t for e in g['events'] if (e['key'],e['velocity'])==(key,v)]
            if Counter(e['layer'] for e in old)!=Counter(e['layer'] for e in new):
                changed.append({'attack_signature':group,'source':old,'target':new})
    return {'same_key_attack_counts':a['key_counts']==b['key_counts'],
            'same_timing_velocity_multiset':timing,'same_keyed_attacks':keyed,
            'same_assigned_attacks':assignment,'same_keyed_gates':gate_equal,
            'changed_assignment_groups':changed,'source':a,'target':b}


def _paired_blocks(spans, size):
    for i in range(len(spans)-2*size+1):
        block=spans[i:i+2*size]
        if any(s['partial'] for s in block) or any(a['span_ticks'][1]!=b['span_ticks'][0] for a,b in zip(block,block[1:])):
            continue
        if [s['signature'] for s in block[:size]]!=[s['signature'] for s in block[size:]]:
            continue
        a,m,b=block[0]['span_ticks'][0],block[size]['span_ticks'][0],block[-1]['span_ticks'][1]
        if m-a==b-m:
            yield a,m,b


def gate_evidence_available(features):
    return not ({w['kind'] for w in features['warnings']} & {'unmatched_attack','unmatched_release','overlapping_same_key'})


def _layouts(notes, gates):
    ordered=sorted(notes,key=lambda n:n['onset_tick'])
    dates=[n['onset_tick'] for n in ordered]
    def layout(a,b):
        return attack_layout(ordered[bisect_left(dates,a):bisect_left(dates,b)],a,b,gates)
    return layout


def percussion_observations(features, block_measures=4):
    if features['profile_declared']!='gm1':
        raise ValueError('Explicit GM1 profile required')
    if block_measures<1:raise ValueError('Positive block size required')
    gates=gate_evidence_available(features)
    spans=measure_grid(features)
    drums=[n for n in features['notes'] if n['channel']==9]
    drum_layout=_layouts(drums,gates)
    for span in spans:
        a,b=span['span_ticks']
        row=drum_layout(a,b)
        if row['attack_count']:
            yield dict(row,kind='percussion_attack_layout',partial_grid_span=span['partial'])
    # CC64 is compared only as a track-local command stream, not device state.
    controlled={source_layer(c) for c in features['controls'] if c['control']==64 and c['channel']!=9}
    scopes=[('gm1_percussion',drums)] + [(layer,[n for n in features['notes'] if source_layer(n)==layer]) for layer in sorted(controlled)]
    for scope,notes in scopes:
        if not notes:continue
        layout=_layouts(notes,gates)
        for a,m,b in _paired_blocks(spans,block_measures):
            x,y=layout(a,m),layout(m,b)
            if not x['attack_count'] or x['attack_count']!=y['attack_count']:continue
            rel=compare_layouts(x,y)
            if scope=='gm1_percussion':
                interesting=(rel['same_key_attack_counts'] and x['distinct_dates']!=y['distinct_dates'] or
                             rel['same_timing_velocity_multiset'] and not rel['same_keyed_attacks'] or
                             bool(rel['changed_assignment_groups']) or rel['same_keyed_gates'] is False)
                if interesting:
                    yield dict(rel,kind='percussion_block_contrast',span_ticks=[a,b],scope=scope)
            elif rel['same_keyed_attacks']:
                def controls(lo,hi):
                    events=[c for c in features['controls'] if source_layer(c)==scope and c['control']==64 and c['tick']<hi]
                    initial=[c for c in events if c['tick']<lo]
                    return {'prior_command':initial[-1] if initial else None,'events':[c for c in events if lo<=c['tick']<hi]}
                ca,cb=controls(a,m),controls(m,b)
                def signature(c,lo):
                    prior=c['prior_command']
                    return (prior['value'] if prior else None,[(e['tick']-lo,e['value']) for e in c['events']])
                if signature(ca,a)!=signature(cb,m):
                    yield dict(rel,kind='controller_command_contrast',span_ticks=[a,b],scope=scope,
                               source_cc64=ca,target_cc64=cb)


def action_constraints(notes, setup, gates=False):
    """Conditional one-attack/one-action budget and surface change time.

    setup maps exact track/channel layers to a declared player and surface;
    surface='gm_key' expands the percussion key, not a physical device claim.
    All limits are caller supplied, in literal actions or ticks.
    """
    assignments=setup['assignments']; players=setup['players']
    groups=defaultdict(lambda:defaultdict(list));unassigned=[]
    for n in notes:
        rule=assignments.get(source_layer(n))
        if rule is None:unassigned.append(n['id']);continue
        person,surface=rule['player'],rule['surface']
        if person not in players:raise ValueError('Unknown declared player '+person)
        if surface=='gm_key':
            if n['channel']!=9:raise ValueError('gm_key surface requires percussion channel')
            surface=f"gm_key:{n['midi_key']}"
        groups[person][n['onset_tick']].append((surface,n))
    result=[]
    for player,by_time in sorted(groups.items()):
        limits=players[player];capacity=limits.get('max_actions')
        if capacity is not None and (type(capacity)!=int or capacity<1):raise ValueError('Invalid action capacity')
        times=sorted(by_time);previous=None
        for t in times:
            group=by_time[t];surfaces=sorted({s for s,n in group})
            if capacity is not None and len(group)>capacity:
                result.append({'kind':'declared_action_budget_exceeded','tick':t,'player':player,
                    'actions':len(group),'max_actions':capacity,'surfaces':surfaces,'note_ids':[n['id'] for s,n in group]})
            if previous:
                prev,old=previous;old_surfaces=sorted({s for s,n in old})
                if len(old_surfaces)==len(surfaces)==1 and old_surfaces!=surfaces:
                    limit=limits.get('min_transition_ticks',{}).get(old_surfaces[0],{}).get(surfaces[0])
                    if limit is not None and (type(limit)!=int or limit<0):raise ValueError('Invalid transition limit')
                    release_gap=t-max(n['release_tick'] for s,n in old) if gates else None
                    result.append({'kind':'declared_surface_transition','player':player,'from':old_surfaces[0],'to':surfaces[0],
                        'span_ticks':[prev,t],'attack_gap_ticks':t-prev,'literal_release_gap_ticks':release_gap,
                        'minimum_attack_gap_ticks':limit,'below_declared_minimum':None if limit is None else t-prev<limit,
                        'source_ids':[n['id'] for s,n in old],'target_ids':[n['id'] for s,n in group]})
            previous=t,group
    return {'setup':setup,'unassigned_note_ids':unassigned,'observations':result,
            'contract':'Each assigned attack consumes one declared action; no inferred limb, movement, instrument or feasibility. Unassigned events excluded.'}
