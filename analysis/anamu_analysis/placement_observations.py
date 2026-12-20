"""Evidence for displaced entries in passages delimited by key activity."""
from collections import defaultdict
from itertools import combinations
from .order_relations import active_runs
from .placement_relations import layer_placement, background_sonority


def placement_observations(formal_rows, features):
    if any(w['kind'] in {'unmatched_attack','unmatched_release','overlapping_same_key','zero_key_duration'}
           for w in features['warnings']):
        return
    regions = {tuple(row['span_ticks']):row['spans'] for row in formal_rows}
    notes = [n for n in features['notes'] if n['channel'] != 9 and n['release_tick'] is not None
             and n['release_tick'] > n['onset_tick']]
    def layer(n):
        return n['track'],n['channel']
    for (start,end), spans in regions.items():
        unit = spans[0]['span_ticks'][1]-start
        size = len(spans)
        relevant = [n for n in notes if n['onset_tick']<end and n['release_tick']>start]
        deltas = [0]*(size+1)
        for n in relevant:
            lo = max(0,(n['onset_tick']-start)//unit)
            hi = min(size,(n['release_tick']-start+unit-1)//unit)
            deltas[lo]+=1
            deltas[hi]-=1
        active = []
        count = 0
        for d in deltas[:-1]:
            count += d
            active.append(count>0)
        grouped = defaultdict(list)
        for i,j in active_runs(active):
            a,b = start+i*unit,start+j*unit
            included = [n for n in relevant if n['onset_tick']<b and n['release_tick']>a]
            if any(n['onset_tick']<a or n['release_tick']>b for n in included):
                continue  # do not compare truncated key intervals
            profiles = defaultdict(list)
            for n in included:
                profiles[layer(n)].append((n['onset_tick']-a,n['midi_key'],n['key_duration_ticks'],n['velocity']))
            grouped[j-i].append((a,b,included,profiles))
        for runs in grouped.values():
            for first,second in combinations(runs,2):
                rel = layer_placement(first[3],second[3])
                if rel is None:
                    continue
                moved = rel['displaced_layer']
                offsets = sorted([rel['first_entry_offset_ticks'],rel['second_entry_offset_ticks']])
                def occurrence(run,entry):
                    a,b,ns,_ = run
                    line = [n for n in ns if layer(n)==moved]
                    background = [n for n in ns if layer(n)!=moved]
                    def snapshot(offset):
                        tick = a+offset
                        active_notes = [n for n in background if n['onset_tick']<=tick<n['release_tick']]
                        return dict(background_sonority([n['midi_key'] for n in active_notes]),
                                    offset_ticks=offset,tick=tick,note_ids=[n['id'] for n in active_notes])
                    return {'span_ticks':[a,b],'entry_tick':a+entry,
                            'displaced_note_ids':[n['id'] for n in line],
                            'background_note_ids':[n['id'] for n in background],
                            'background_at_compared_offsets':[snapshot(t) for t in offsets]}
                a = occurrence(first,rel['first_entry_offset_ticks'])
                b = occurrence(second,rel['second_entry_offset_ticks'])
                yield dict(rel,first=a,second=b,span_ticks=[first[0],second[1]],measure_ticks=unit,
                           scope='literal key intervals; no acoustic sustain or formal boundary inference')
