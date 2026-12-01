"""Compare registered material and its redistribution across explicit grid blocks."""
from collections import Counter, defaultdict
from bisect import bisect_right
from .melodic_relations import compare_realizations, occurrence
from .texture_relations import layer_id


def attack_comparison(source, target, start_a, start_b, length):
    """Compare exact relative attack dates, registered pitches and class multisets.

    No matching through changed onsets, and no forced correspondence between
    simultaneous members of a pitch class. The comparison is attack-only.
    """
    groups = []
    for notes,start in ((source,start_a),(target,start_b)):
        by_time = defaultdict(list)
        for n in notes:
            t = n['onset_tick']-start
            if 0<=t<length:
                by_time[t].append(n)
        groups.append(by_time)
    a,b=groups
    common_classes=common_keys=common_class_events=common_key_events=0
    rows=[]
    def evidence(notes):
        return [{'id':n['id'],'key':n['midi_key'],'layer':layer_id(n),
                 'duration_ticks':n['key_duration_ticks']} for n in notes]
    for t in sorted(a.keys()|b.keys()):
        x,y=a[t],b[t]
        kx,ky=Counter(n['midi_key'] for n in x),Counter(n['midi_key'] for n in y)
        px,py=Counter(n['midi_key']%12 for n in x),Counter(n['midi_key']%12 for n in y)
        common_classes+=len(px.keys()&py.keys())
        common_keys+=len(kx.keys()&ky.keys())
        common_class_events+=sum((px&py).values())
        common_key_events+=sum((kx&ky).values())
        rows.append({'relative_tick':t,'source':evidence(x),'target':evidence(y),
                     'common_pitch_classes':sorted(px.keys()&py.keys()),
                     'removed_class_multiplicity':sorted((px-py).items()),
                     'added_class_multiplicity':sorted((py-px).items()),
                     'registered_multiset_equal':kx==ky,'class_multiset_equal':px==py,
                     'class_set_equal':px.keys()==py.keys()})
    return {'comparison_length_ticks':length,'source_attacks':sum(map(len,a.values())),
            'target_attacks':sum(map(len,b.values())), 'common_distinct_class_date_pairs':common_classes,
            'common_distinct_key_date_pairs':common_keys,'common_class_events':common_class_events,
            'common_registered_events':common_key_events,
            'all_class_sets_equal':all(r['class_set_equal'] for r in rows),
            'all_class_multisets_equal':all(r['class_multiset_equal'] for r in rows),
            'all_registered_multisets_equal':all(r['registered_multiset_equal'] for r in rows),
            'attack_groups':rows}


def active_comparison(frames_a, frames_b, notes, start_a, start_b, length,
                      exclude_a=(), exclude_b=()):
    """Compare key-down states on the union of both relative boundary grids.

    Existing frames may begin before the compared block or end after it.
    A gap is an empty key-down state, not a claim of acoustic silence.
    """
    streams=[]
    bounds={0,length}
    for frames,start,excluded in ((frames_a,start_a,set(exclude_a)),(frames_b,start_b,set(exclude_b))):
        stream=[]
        for f in frames:
            a,b=max(0,f['span'][0]-start),min(length,f['span'][1]-start)
            if a>=b:continue
            ids=[uid for uid in f['ids'] if uid not in excluded]
            stream.append((a,b,ids))
            bounds.update((a,b))
        streams.append(stream)
    indices=[0,0]
    def at(t,i):
        stream=streams[i]
        while indices[i]<len(stream) and stream[indices[i]][1]<=t:indices[i]+=1
        if indices[i]<len(stream) and stream[indices[i]][0]<=t:return stream[indices[i]][2]
        return []
    hist=Counter()
    intervals=[]
    times=sorted(bounds)
    for a,b in zip(times,times[1:]):
        x,y=at(a,0),at(a,1)
        kx,ky=Counter(notes[uid]['midi_key'] for uid in x),Counter(notes[uid]['midi_key'] for uid in y)
        px,py=Counter(notes[uid]['midi_key']%12 for uid in x),Counter(notes[uid]['midi_key']%12 for uid in y)
        dt=b-a
        if x or y:hist['either_active_ticks']+=dt
        if x and y:hist['both_active_ticks']+=dt
        if not x and not y:hist['both_empty_ticks']+=dt
        if px.keys()==py.keys():hist['equal_class_set_ticks']+=dt
        if px==py:hist['equal_class_multiset_ticks']+=dt
        if kx==ky:hist['equal_registered_multiset_ticks']+=dt
        if x and px.keys()<=py.keys():hist['source_classes_contained_ticks']+=dt
        if y and py.keys()<=px.keys():hist['target_classes_contained_ticks']+=dt
        intervals.append({'relative_span_ticks':[a,b],'source_ids':x,'target_ids':y,
                          'source_pitch_classes':sorted(px),'target_pitch_classes':sorted(py),
                          'equal_registered_multiset':kx==ky})
    return {'comparison_length_ticks':length,'ticks_by_relation':dict(hist),
            'intervals':intervals,'time_basis':'literal key-down states; includes held notes from before each block'}


def selected_paths(notes):
    """Return complete monophonic layer paths or explicitly selected upper anchors."""
    layers=defaultdict(list)
    for n in notes:
        layers[layer_id(n)].append(n)
    for layer,group in sorted(layers.items()):
        group.sort(key=lambda n:(n['onset_tick'],n['midi_key'],n['id']))
        if any(n['release_tick'] is None or n['release_tick']<=n['onset_tick'] for n in group):
            continue
        if all(a['release_tick']<=b['onset_tick'] for a,b in zip(group,group[1:])):
            yield layer,'block_monophonic_attack_path',group
        else:
            by_time=defaultdict(list)
            for n in group:by_time[n['onset_tick']].append(n)
            path=[]
            for tick,attacks in sorted(by_time.items()):
                top=max(n['midi_key'] for n in attacks)
                choices=[n for n in attacks if n['midi_key']==top]
                if len(choices)!=1:break
                path.append(choices[0])
            else:
                if all(a['release_tick']<=b['onset_tick'] for a,b in zip(path,path[1:])):
                    yield layer,'highest_attack_anchor',path


def _event_profile(notes,start):
    return Counter((layer_id(n),n['onset_tick']-start,n['midi_key'],n['key_duration_ticks'],n['velocity']) for n in notes)


def reorchestration_relations(blocks, minimum_attacks=4, note_lookup=None):
    """Find nearest disjoint earlier block per source path with exact octave relation.

    The full selected attack path must match at the same grid-relative dates;
    changed background is required. The output does not infer voice membership.
    """
    history=defaultdict(dict)
    for block in blocks:
        lo,hi=block['span_ticks']
        for layer,selection,path in selected_paths(block['notes']):
            if len(path)<minimum_attacks or len({n['midi_key'] for n in path})<2:
                continue
            signature=(block['grid_signature'],tuple((n['onset_tick']-lo,n['midi_key']-path[0]['midi_key']) for n in path),path[0]['midi_key']%12)
            previous=history[signature]
            for (source_layer,source_selection), candidates in sorted(previous.items()):
                for old,old_path in reversed(candidates):
                    a,b=old['span_ticks']
                    if b>lo:continue
                    length=min(b-a,hi-lo)
                    if any(n['onset_tick']-a>=length for n in old_path) or any(n['onset_tick']-lo>=length for n in path):continue
                    relation=compare_realizations(old_path,path,1)
                    if relation is None:continue
                    ids_a={n['id'] for n in old_path};ids_b={n['id'] for n in path}
                    background_a=[n for n in old['notes'] if n['id'] not in ids_a and n['onset_tick']-a<length]
                    background_b=[n for n in block['notes'] if n['id'] not in ids_b and n['onset_tick']-lo<length]
                    if source_layer==layer and _event_profile(background_a,a)==_event_profile(background_b,lo):continue
                    layers_a={layer_id(n) for n in old['notes'] if n['onset_tick']-a<length}
                    layers_b={layer_id(n) for n in block['notes'] if n['onset_tick']-lo<length}
                    active = {}
                    if note_lookup is not None:
                        active = {'whole_active_comparison':active_comparison(old['frames'],block['frames'],note_lookup,a,lo,length),
                                  'background_active_comparison':active_comparison(old['frames'],block['frames'],note_lookup,a,lo,length,ids_a,ids_b)}
                    yield {'span_ticks':[a,hi],'source_block_ticks':[a,b],'target_block_ticks':[lo,hi],
                           'source_partial_grid_span':old['partial_grid_span'],'target_partial_grid_span':block['partial_grid_span'],
                           'source':dict(occurrence(source_layer,old_path),selection=source_selection),
                           'target':dict(occurrence(layer,path),selection=selection),
                           'path_relation':relation,'layers_entered':sorted(layers_b-layers_a),
                           'layers_left':sorted(layers_a-layers_b),'layers_continuing':sorted(layers_a&layers_b),
                           'whole_attack_comparison':attack_comparison(old['notes'],block['notes'],a,lo,length),
                           'background_attack_comparison':attack_comparison(background_a,background_b,a,lo,length),
                           'background_registered_commands_equal':_event_profile(background_a,a)==_event_profile(background_b,lo),
                           'comparison_scope':'attacks in explicit grid blocks; shorter observed block bounds comparison',**active}
                    break
            previous.setdefault((layer,selection),[]).append((block,path))


def reorchestration_observations(features, segments=None, block_measures=4):
    """Use explicit measure windows, with an explicitly marked partial tail."""
    from .formal_observations import formal_observations
    if block_measures<1:raise ValueError('Positive measure count required')
    lookup={n['id']:n for n in features['notes']}
    spans={}
    for row in formal_observations(features,include_partial=True):
        for s in row['spans']:
            key=tuple(s['span_ticks'])
            item=spans.setdefault(key,{'signature':tuple(row['signature']),'partial':s['partial_grid_span'],'ids':[]})
            item['ids'].extend(s['note_ids'])
    windows=sorted(spans)
    blocks=[]
    frames=[f for segment in segments for f in segment] if segments is not None else []
    frame_ends=[f['span'][1] for f in frames]
    for i in range(len(windows)-block_measures+1):
        run=windows[i:i+block_measures]
        if any(a[1]!=b[0] for a,b in zip(run,run[1:])):continue
        lo,hi=run[0][0],run[-1][1]
        if any(spans[s]['partial'] for s in run[:-1]):continue
        notes=[lookup[uid] for s in run for uid in spans[s]['ids']]
        fstart=bisect_right(frame_ends,lo)
        fend=fstart
        while fend<len(frames) and frames[fend]['span'][0]<hi:fend+=1
        blocks.append({'span_ticks':[lo,hi],'frames':frames[fstart:fend],'partial_grid_span':spans[run[-1]]['partial'],
                       'grid_signature':tuple((a-lo,spans[(a,b)]['signature']) for a,b in run),'notes':notes})
    yield from reorchestration_relations(blocks,note_lookup=lookup if segments is not None else None)
