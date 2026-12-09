"""Continuous texture and multiscale attack independence on declared source layers."""
from collections import Counter, defaultdict
from itertools import combinations
from .texture_relations import texture_profile, synchronized_runs, layer_id


def _rhythm_pairs(attacks,lo,hi,ppq):
    result=[]
    for x,y in combinations(sorted(attacks),2):
        a={t for t in attacks[x] if lo<=t<hi};b={t for t in attacks[y] if lo<=t<hi}
        if not a or not b:continue
        scales=[]
        for size in (max(1,ppq//4),ppq,4*ppq):
            p={(t-lo)//size for t in a};q={(t-lo)//size for t in b}
            scales.append({'bin_ticks':size,'occupied_bins':[len(p),len(q)],
                           'shared_bins':len(p&q),'union_bins':len(p|q)})
        result.append({'layers':[x,y],'distinct_attack_dates':[len(a),len(b)],
                       'simultaneous_attack_dates':sorted(a&b),'exclusive_attack_dates':[sorted(a-b),sorted(b-a)],
                       'coarse_grid_comparisons':scales})
    return result


def continuous_layer_context(frames,notes,attacks,span,ppq,*,layer_key=layer_id):
    """Attack samples and duration-integrated states are explicitly different measures."""
    lo,hi=span
    if ppq<=0 or hi<=lo:raise ValueError('Invalid clock')
    if len(attacks)>64 or len(frames)>40000:return {'status':'blocked','reason':'scope_budget'}
    profile=texture_profile(frames,notes,span,layer_key=layer_key)
    dates=defaultdict(set)
    for layer,ticks in attacks.items():
        for t in ticks:
            if lo<=t<hi:dates[t].add(layer)
    trajectory=[];attack_density=Counter();continuous_ambitus=Counter();attack_ambitus=Counter()
    previous=None;transitions=[]
    for f in frames:
        a,b=max(lo,f['span'][0]),min(hi,f['span'][1])
        if a>=b:continue
        ns=[notes[u] for u in f['ids']]
        if not ns:continue
        groups=defaultdict(list)
        for n in ns:groups[layer_key(n)].append(n['midi_key'])
        keys=[n['midi_key'] for n in ns]; low,high=min(keys),max(keys)
        r={'span_ticks':[a,b],'layers':sorted(groups),'note_ids':f['ids'],
           'registered_range':[low,high],'ambitus':high-low,'pitch_classes':sorted({k%12 for k in keys}),
           'lowest_layers':sorted(l for l,ks in groups.items() if low in ks),
           'highest_layers':sorted(l for l,ks in groups.items() if high in ks),
           'attacking_layers':sorted(dates.get(a,()))}
        trajectory.append(r);continuous_ambitus[high-low]+=b-a
        # A frame need not start at every attack in an arbitrary supplied clock.
        if previous and previous['span_ticks'][1]==a:
            old=set(previous['layers']);new=set(r['layers'])
            if old!=new:kind='inventory_change'
            elif previous['lowest_layers']!=r['lowest_layers'] or previous['highest_layers']!=r['highest_layers']:kind='extremal_owner_change'
            elif previous['registered_range']!=r['registered_range']:kind='envelope_change'
            elif previous['pitch_classes']!=r['pitch_classes']:kind='internal_collection_change'
            else:kind='unchanged_envelope_and_collection'
            transitions.append({'tick':a,'kind':kind,'before_ids':previous['note_ids'],'after_ids':r['note_ids'],
                                'entered_layers':sorted(new-old),'exited_layers':sorted(old-new)})
        previous=r
    fi=0;attack_samples=[];attack_transitions=[]
    for t in sorted(dates):
        while fi<len(trajectory) and trajectory[fi]['span_ticks'][1]<=t:fi+=1
        if fi<len(trajectory) and trajectory[fi]['span_ticks'][0]<=t<trajectory[fi]['span_ticks'][1]:
            r=trajectory[fi];attack_density[len(r['layers'])]+=1;attack_ambitus[r['ambitus']]+=1
            sample=dict(r,tick=t,attacking_layers=sorted(dates[t]),frame_index=fi)
            if attack_samples:
                p=attack_samples[-1]
                silence=sum(max(0,y['span_ticks'][0]-x['span_ticks'][1]) for x,y in zip(trajectory[p['frame_index']:fi+1],trajectory[p['frame_index']+1:fi+1]))
                kind=('inventory_change' if p['layers']!=sample['layers'] else
                      'extremal_owner_change' if p['lowest_layers']!=sample['lowest_layers'] or p['highest_layers']!=sample['highest_layers'] else
                      'envelope_change' if p['registered_range']!=sample['registered_range'] else
                      'internal_collection_change' if p['pitch_classes']!=sample['pitch_classes'] else 'unchanged_envelope_and_collection')
                attack_transitions.append(dict(from_tick=p['tick'],to_tick=t,kind=kind,silence_between_ticks=silence,
                    before_ids=p['note_ids'],after_ids=sample['note_ids']))
            attack_samples.append(sample)
    # Same exact-date and coarse-grid comparison per four-quarter window and globally.
    windows=[]
    for a in range(lo,hi,4*ppq):
        b=min(hi,a+4*ppq)
        local=_rhythm_pairs(attacks,a,b,ppq)
        if local:windows.append({'span_ticks':[a,b],'pairs':local})
    return {'status':'observed','span_ticks':list(span),'continuous_profile':profile,
            'continuous_ambitus_ticks':dict(continuous_ambitus),'attack_sampled_layer_counts':dict(attack_density),
            'attack_sampled_ambitus_counts':dict(attack_ambitus),'trajectory':trajectory,'transitions':transitions,
            'attack_samples':attack_samples,'attack_transitions':attack_transitions,
            'attack_transition_counts':dict(Counter(r['kind'] for r in attack_transitions)),
            'transition_counts':dict(Counter(r['kind'] for r in transitions)),
            'whole_span_rhythm_pairs':_rhythm_pairs(attacks,lo,hi,ppq),'local_rhythm_windows':windows,
            'limits':['source layers, not inferred perceptual streams','coarse bins depend on declared origin and scale',
                      'key/written occupancy, not acoustic sustain, loudness or salience']}


def written_layer_context(score):
    """Reuse individual written pitches but count tie chains as single attacks."""
    notes={n['id']:n for n in score['written_events'] if n['kind']=='pitched'}
    starts=defaultdict(list);ends=defaultdict(list);attacks=defaultdict(set)
    for n in notes.values():
        starts[n['onset_tick']].append(n['id']);ends[n['release_tick']].append(n['id'])
        if n['attack']:attacks[n['line']].add(n['onset_tick'])
    active=set();frames=[];dates=sorted(starts.keys()|ends.keys())
    for a,b in zip(dates,dates[1:]):
        active.difference_update(ends[a]);active.update(starts[a])
        if active:frames.append({'span':[a,b],'ids':sorted(active)})
    result=continuous_layer_context(frames,notes,attacks,[0,score['end_tick']],score['ticks_per_quarter'],layer_key=lambda n:n['line'])
    if result['status']=='observed':
        result['coordinate_system']='written_segments_and_explicit_line_addresses'
        runs=[]
        # A chord is a barrier, not a reason to discard the whole line.
        from .kern_io import monophonic_runs
        for x,y in combinations(sorted(score['spines']),2):
            for a in monophonic_runs(score['spines'][x]):
                for b in monophonic_runs(score['spines'][y]):
                    runs.extend(synchronized_runs({x:a,y:b}))
        result['synchronized_runs']=runs
    return result


def midi_layer_context(frames,features,lines):
    notes={n['id']:n for n in features['notes'] if n['channel']!=9}
    attacks=defaultdict(set)
    for n in notes.values():
        if n['release_tick'] is not None and n['release_tick']>n['onset_tick']:
            attacks[layer_id(n)].add(n['onset_tick'])
    result=continuous_layer_context(frames,notes,attacks,[0,features['end_tick']],features['ticks_per_quarter'])
    if result['status']=='observed':
        result['coordinate_system']='midi_track_channel_key_intervals'
        result['synchronized_runs']=list(synchronized_runs(lines))
    return result
