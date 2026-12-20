"""Layer geometry and exact temporal relations, without inferred voices or loudness."""
from collections import Counter, defaultdict
from itertools import combinations
from bisect import bisect_right
from .melodic_relations import split_at_extended_silences


def layer_id(note):
    return f"track:{note['track']}:channel:{note['channel']}"


def texture_profile(frames, notes, span, *, layer_key=layer_id):
    """Integrate simultaneous geometry over one explicit span, including silence.

    Frames are disjoint half-open active-key intervals with original note IDs.
    Layer counts, key counts, and pitch-class counts are different quantities.
    """
    lo, hi = span
    if hi <= lo:
        raise ValueError('Nonpositive texture span')
    layers, pairs = {}, {}
    hist = {name: Counter() for name in ('layers', 'notes', 'registered_keys', 'pitch_classes')}
    activity = 0
    for frame in frames:
        a,b = max(lo,frame['span'][0]),min(hi,frame['span'][1])
        if a>=b:
            continue
        dt = b-a
        groups = defaultdict(list)
        for uid in frame['ids']:
            n = notes[uid]
            groups[layer_key(n)].append(n)
        keys = [n['midi_key'] for group in groups.values() for n in group]
        activity += dt
        for name,count in zip(hist, (len(groups),len(keys),len(set(keys)),len({k%12 for k in keys}))):
            hist[name][count] += dt
        for layer,group in groups.items():
            row = layers.setdefault(layer, {'active_ticks':0,'note_ticks':0,'lowest_ticks':0,'highest_ticks':0,
                'keys':set(),'program_commands_seen':set(),'ids':set(),'polyphonic_ticks':0})
            pitches = [n['midi_key'] for n in group]
            row['active_ticks'] += dt
            row['note_ticks'] += dt*len(group)
            row['polyphonic_ticks'] += dt*(len(group)>1)
            row['lowest_ticks'] += dt*(min(pitches)==min(keys))
            row['highest_ticks'] += dt*(max(pitches)==max(keys))
            row['keys'].update(pitches)
            row['ids'].update(n['id'] for n in group)
            row['program_commands_seen'].update(n.get('program_seen_in_source_track_zero_based') for n in group)
        for x,y in combinations(sorted(groups),2):
            gx,gy = groups[x],groups[y]
            kx,ky = [n['midi_key'] for n in gx],[n['midi_key'] for n in gy]
            row = pairs.setdefault((x,y), {'coactive_ticks':0,'shared_registered_key_ticks':0,
                'shared_pc_ticks':0,'octave_separated_pair_ticks':0,'range_overlap_ticks':0,
                'x_strictly_below_ticks':0,'y_strictly_below_ticks':0,'pair_interval_ticks':Counter(),
                'shared_key_evidence':[],'octave_evidence':[]})
            row['coactive_ticks'] += dt
            row['range_overlap_ticks'] += dt*(max(min(kx),min(ky))<=min(max(kx),max(ky)))
            row['x_strictly_below_ticks'] += dt*(max(kx)<min(ky))
            row['y_strictly_below_ticks'] += dt*(max(ky)<min(kx))
            row['shared_registered_key_ticks'] += dt*bool(set(kx)&set(ky))
            row['shared_pc_ticks'] += dt*bool({k%12 for k in kx}&{k%12 for k in ky})
            unisons, octaves = [], []
            for n in gx:
                for m in gy:
                    diff = m['midi_key']-n['midi_key']
                    row['pair_interval_ticks'][diff] += dt
                    if diff==0:
                        unisons.append([n['id'],m['id']])
                    elif diff%12==0:
                        octaves.append([n['id'],m['id']])
            if unisons:
                row['shared_key_evidence'].append({'span_ticks':[a,b],'note_pairs':unisons})
            if octaves:
                row['octave_separated_pair_ticks'] += dt
                row['octave_evidence'].append({'span_ticks':[a,b],'note_pairs':octaves})
    for h in hist.values():
        if hi-lo>activity:
            h[0] += hi-lo-activity
    for row in layers.values():
        row['register'] = [min(row['keys']),max(row['keys'])]
        row['keys'] = sorted(row['keys'])
        row['ids'] = sorted(row['ids'])
        row['program_commands_seen'] = sorted(row['program_commands_seen'], key=lambda v:(v is not None,v))
    return {'span_ticks':list(span),'activity_ticks':activity,
            'density_ticks':{k:sorted(v.items()) for k,v in hist.items()},
            'layers':[dict(v,layer=k) for k,v in sorted(layers.items())],
            'layer_pairs':[dict(v,layers=list(k),pair_interval_ticks=sorted(v['pair_interval_ticks'].items()))
                           for k,v in sorted(pairs.items())]}


def synchronized_runs(lines, minimum_attacks=3):
    """Maximal consecutive one-note-per-layer coattacks with constant pitch shift.

    Durations and gaps remain observable, not requirements of identical attacks.
    A fixed octave shift is stronger than mere coactivity of the same class.
    """
    for a,b in combinations(sorted(lines),2):
        left,right = lines[a],lines[b]
        i=j=0
        breaks = {r[0]['id'] for notes in (left,right) for r in split_at_extended_silences(notes)[1:]}
        run=[]
        def emit(run):
            if len(run)<minimum_attacks:
                return None
            shift=run[0][1]['midi_key']-run[0][0]['midi_key']
            return {'layers':[a,b],'span_ticks':[run[0][0]['onset_tick'],max(n['release_tick'] for p in run for n in p)],
                'shift_semitones':shift,'octave_or_unison':shift%12==0,'attacks':len(run),
                'pitch_varies':len({n['midi_key'] for n,_ in run})>1,
                'equal_releases':sum(x['release_tick']==y['release_tick'] for x,y in run),
                'pairs':[{'ids':[x['id'],y['id']],'onset_tick':x['onset_tick'],
                          'keys':[x['midi_key'],y['midi_key']], 'release_ticks':[x['release_tick'],y['release_tick']]} for x,y in run]}
        while i<len(left) and j<len(right):
            x,y=left[i],right[j]
            if x['onset_tick']==y['onset_tick']:
                shift=y['midi_key']-x['midi_key']
                if run and (shift!=run[-1][1]['midi_key']-run[-1][0]['midi_key'] or x['id'] in breaks or y['id'] in breaks):
                    result=emit(run)
                    if result: yield result
                    run=[]
                run.append((x,y));i+=1;j+=1
            else:
                result=emit(run)
                if result: yield result
                run=[]
                if x['onset_tick']<y['onset_tick']:i+=1
                else:j+=1
        result=emit(run)
        if result:yield result


def texture_observations(segments,features,lines):
    from .formal_observations import formal_observations
    frames=[f for segment in segments for f in segment]
    notes={n['id']:n for n in features['notes']}
    spans={tuple(s['span_ticks']):s['partial_grid_span'] for r in formal_observations(features,include_partial=True) for s in r['spans']}
    ends=[f['span'][1] for f in frames]
    rows=[]
    for span,partial in sorted(spans.items()):
        selected=[]
        i=bisect_right(ends,span[0])
        while i<len(frames) and frames[i]['span'][0]<span[1]:
            selected.append(frames[i]);i+=1
        row=texture_profile(selected,notes,span)
        row['partial_grid_span']=partial
        row['percussion_attack_ids']=[n['id'] for n in features['notes'] if n['channel']==9 and span[0]<=n['onset_tick']<span[1]]
        rows.append(row)
        yield dict(row,kind='texture_profile')
    # A change of active layer inventory is an observed boundary, not a section label.
    for a,b in zip(rows,rows[1:]):
        if a['span_ticks'][1]!=b['span_ticks'][0]:continue
        x,y=({l['layer'] for l in row['layers']} for row in (a,b))
        if x!=y:
            yield {'kind':'texture_inventory_change','span_ticks':[a['span_ticks'][0],b['span_ticks'][1]],
                   'boundary_tick':b['span_ticks'][0],'entered':sorted(y-x),'left':sorted(x-y),
                   'continuing':sorted(x&y),'before_density_ticks':a['density_ticks'],'after_density_ticks':b['density_ticks']}
    for row in synchronized_runs(lines):
        yield dict(row,kind='synchronized_layer_run')
