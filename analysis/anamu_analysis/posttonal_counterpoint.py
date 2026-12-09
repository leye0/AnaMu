"""Post-tonal vertical aggregates and independent declared clocks.

The vocabulary describes event geometry, not a diagnosis of style or perceptual
fusion. Registered clusters, pitch classes and source-layer counts are separate.
"""
from collections import Counter, defaultdict
from itertools import combinations
from .score_tonal_context import written_frames
from .melodic_relations import cross_line_transformations


def _runs(keys):
    groups=[]
    for k in sorted(set(keys)):
        if not groups or k!=groups[-1][-1]+1:groups.append([])
        groups[-1].append(k)
    return [g for g in groups if len(g)>=2]


def _eligible_runs(lines):
    # Simultaneous or overlapping notes constitute barriers for a single-line
    # affine comparison, not separate inferred voices.
    runs={}
    for line,ns in lines.items():
        group=[];until=-1;out=[]
        by_date=defaultdict(list)
        for n in ns:by_date[n['onset_tick']].append(n)
        for t,row in sorted(by_date.items()):
            if len(row)!=1 or t<until:
                if group:
                    # Last note may itself be involved in the overlap.
                    if group[-1]['release_tick']>t:group.pop()
                    if group:out.append(group)
                    group=[]
                until=max(until,max(n['release_tick'] for n in row))
                continue
            group.append(row[0]);until=row[0]['release_tick']
        if group:out.append(group)
        runs[line]=out
    return runs


def _profile(lines, max_frames=40000):
    frames=written_frames(lines)
    if len(frames)>max_frames:return dict(status='blocked',reason='frame_budget')
    if sum(len(f['ids'])*(len(f['ids'])-1)//2 for f in frames)>2000000:
        return dict(status='blocked',reason='vertical_pair_budget')
    notes={n['id']:n for ns in lines.values() for n in ns}
    rows=[];transitions=[];counts=Counter();attacks=defaultdict(set)
    for line,ns in lines.items():
        for n in ns:attacks[n['onset_tick']].add(line)
    prev=None
    for f in frames:
        a,z=f['span'];keys=f['keys'];ids=f['ids']
        layers=sorted({notes[u]['line'] for u in ids})
        pcs=sorted({k%12 for k in keys});cluster=_runs(keys)
        row=dict(span_ticks=[a,z],note_ids=ids,layers=layers,
            attacking_layers=sorted(attacks[a]),registered_bounds=[keys[0],keys[-1]],
            distinct_registered_pitch_count=len(set(keys)),pitch_classes=pcs,
            contiguous_registered_clusters=cluster,interval_class_counts=dict(Counter(
                min((y-x)%12,(x-y)%12) for x,y in combinations(keys,2))))
        counts['coactive_ticks']+=(z-a) if len(layers)>1 else 0
        counts['cluster_ticks']+=(z-a) if cluster else 0
        counts['fully_chromatic_ticks']+=(z-a) if len(pcs)==12 else 0
        if attacks[a]:
            counts['attack_dates']+=1
            counts['asynchronous_attack_dates']+=len(layers)>1 and set(attacks[a])!=set(layers)
        if prev and prev['span_ticks'][1]==a:
            stable_layers=prev['layers']==layers
            stable_bounds=prev['registered_bounds']==row['registered_bounds']
            changed=prev['pitch_classes']!=pcs
            kind=('inventory_change' if not stable_layers else 'envelope_change' if not stable_bounds else
                  'internal_collection_change' if changed else 'stable_collection')
            transitions.append(dict(tick=a,kind=kind,previous_note_ids=prev['note_ids'],note_ids=ids,
                added_pitch_classes=sorted(set(pcs)-set(prev['pitch_classes'])),
                removed_pitch_classes=sorted(set(prev['pitch_classes'])-set(pcs))))
            counts[kind]+=1
        rows.append(row);prev=row
    counts['frame_count']=len(rows)
    return dict(status='observed',summary=dict(counts),frames=rows,transitions=transitions,
                maximum_active_layers=max((len(r['layers']) for r in rows),default=0),
                maximum_registered_cluster=max((len(c) for r in rows for c in r['contiguous_registered_clusters']),default=0))


def mobile_clock_comparison(lines,spec):
    """Finite caller-declared relative starts; compare constraints, not generate music."""
    offsets=spec['offsets_ticks_by_line'];forbidden=spec.get('forbidden_interval_classes',[])
    if not set(offsets)<=set(lines) or not offsets:raise ValueError('Unknown mobile layer')
    if not set(forbidden)<=set(range(7)):raise ValueError('Interval classes must be 0..6')
    choices=[]
    from itertools import product
    total=1
    for line in sorted(lines):
        vals=offsets.get(line,[0])
        if not vals or any(type(v)!=int for v in vals):raise ValueError('Expected integer offsets')
        vals=sorted(set(vals));total*=len(vals);choices.append((line,vals))
    if total>128:return dict(status='blocked',reason='clock_alternative_budget',alternative_count=total)
    result=[]
    for values in product(*(vs for _,vs in choices)):
        shifts=dict(zip((line for line,_ in choices),values))
        shifted={line:[dict(n,onset_tick=n['onset_tick']+shifts[line],release_tick=n['release_tick']+shifts[line]) for n in ns]
                 for line,ns in lines.items()}
        if any(n['onset_tick']<0 for ns in shifted.values() for n in ns):
            result.append(dict(offsets=shifts,status='blocked',reason='negative_onset'));continue
        p=_profile(shifted)
        if p['status']!='observed':
            result.append(dict(offsets=shifts,**p));continue
        conflicts=[];coactive=0
        lookup={n['id']:n for ns in shifted.values() for n in ns}
        for f in p['frames']:
            if len(f['layers'])<2:continue
            coactive+=f['span_ticks'][1]-f['span_ticks'][0]
            pairs=[]
            for a,b in combinations((lookup[u] for u in f['note_ids']),2):
                if a['line']==b['line']:continue
                ic=min((a['midi_key']-b['midi_key'])%12,(b['midi_key']-a['midi_key'])%12)
                if ic in forbidden:pairs.append(dict(note_ids=[a['id'],b['id']],interval_class=ic))
            if pairs:conflicts.append(dict(span_ticks=f['span_ticks'],pairs=pairs))
        result.append(dict(offsets=shifts,status='observed',coactive_ticks=coactive,
            conflict_ticks=sum(r['span_ticks'][1]-r['span_ticks'][0] for r in conflicts),conflicts=conflicts,
            constraint_result='not_demonstrated' if not coactive else 'conflict' if conflicts else 'supported'))
    return dict(status='observed',alternatives=result,forbidden_interval_classes=sorted(set(forbidden)),
                limits=['only enumerated offsets; no claim of arbitrary free timing','zero coactivity is not a successful vertical constraint',
                        'cross-layer intervals only; no aesthetic evaluation or note generation'])


def posttonal_context(lines,*,mobile_spec=None,max_pairs=2000000,max_results=12000):
    if not any(lines.values()):return dict(status='unavailable',reason='no_pitched_events',micropolyphony_verdict='not_established')
    if len(lines)>96 or sum(map(len,lines.values()))>12000:
        return dict(status='blocked',reason='scope_budget')
    p=_profile(lines)
    if p['status']!='observed':return p
    runs=_eligible_runs(lines)
    upper=sum(max(0,len(a)-2)*max(0,len(b)-2) for x,y in combinations(sorted(runs),2)
              for a in runs[x] for b in runs[y])
    transforms=[]
    if upper<=max_pairs:
        blocked=False
        for x,y in combinations(sorted(runs),2):
            for a in runs[x]:
                for b in runs[y]:
                    for r in cross_line_transformations({x:a,y:b},min_attacks=3):
                        transforms.append(r)
                        if len(transforms)>max_results:
                            blocked=True;break
                    if blocked:break
                if blocked:break
            if blocked:break
        imitation=dict(status='blocked',reason='result_budget') if blocked else dict(status='observed',
            counts=dict(Counter(r['pitch_transform'] for r in transforms)),
            coactive_count=sum(r['key_interval_overlap_ticks']>0 for r in transforms),
            nonunit_clock_count=sum(r['time_scale']!=[1,1] for r in transforms),relations=transforms)
    else:imitation=dict(status='blocked',reason='pair_budget')
    return dict(p,imitation=dict(imitation,pair_upper_bound=upper),layer_count=len(lines),
        mobile_clock_comparison=mobile_clock_comparison(lines,mobile_spec) if mobile_spec else None,
        micropolyphony_verdict='not_established',limits=[
            'registered clusters are literal adjacent semitones, not pitch-class adjacency',
            'asynchrony is relative to active source layers, not independent performer clocks',
            'affine candidates use monophonic runs, not inferred lines or serial rows',
            'neither density nor canon implies micropolyphony or perceptual fusion; audio and contextual evidence required'])


def musicxml_posttonal(score):
    from .notation_counterpoint import _score_notes
    ns=_score_notes(score)
    if ns is None:return dict(status='blocked',reason='inconsistent_tie_pitch')
    lines=defaultdict(list)
    for n in ns.values():lines[n['line']].append(n)
    return posttonal_context(lines)


def midi_posttonal(features, mobile_spec=None):
    from .percussion_relations import gate_evidence_available
    if not gate_evidence_available(features):
        return dict(status='blocked',reason='unreliable_midi_key_intervals')
    lines=defaultdict(list)
    for n in features['notes']:
        if n['channel']==9:continue
        line=f"track:{n['track']}:channel:{n['channel']}"
        lines[line].append(dict(n,line=line,kind='note'))
    return posttonal_context(lines,mobile_spec=mobile_spec)
