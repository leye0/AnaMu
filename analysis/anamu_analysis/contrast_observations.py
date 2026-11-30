"""Align complete measure runs and relate independent changes to terminal collections."""
from collections import Counter, defaultdict
from .order_relations import active_runs
from .contrast_relations import independent_contrasts, terminal_collection_arrivals


def contrast_observations(formal_rows, features):
    regions = defaultdict(list)
    for row in formal_rows:
        regions[tuple(row['span_ticks'])].append(row)
    notes = {n['id']:n for n in features['notes']}
    ambiguous = any(w['kind'] in {'unmatched_attack','unmatched_release','overlapping_same_key'}
                    for w in features['warnings'])
    for region, rows in regions.items():
        spans = rows[0]['spans']
        layers = {(row['source_partition']['track'],row['source_partition']['channel']):row['spans'] for row in rows}
        by_span = [[uid for layer in layers.values() for uid in layer[i]['note_ids']] for i in range(len(spans))]
        combined = [tuple(sorted((notes[uid]['onset_tick']-span['span_ticks'][0],notes[uid]['track'],
                                  notes[uid]['channel'],notes[uid]['midi_key']) for uid in ids))
                    for span,ids in zip(spans,by_span)]
        length_groups = defaultdict(list)
        for start,end in active_runs(combined):
            length_groups[end-start].append((start,end))
        for length, runs in length_groups.items():
            if length < 2 or len(runs) < 4:
                continue
            profiles = [{(i,track,channel):tuple((t,key) for t,keys in layer[start+i]['attack_profile'] for key in keys)
                         for (track,channel),layer in layers.items() for i in range(length)} for start,end in runs]
            for relation in independent_contrasts(profiles):
                selected = [runs[i] for i in relation['passage_indices']]
                def occurrence(start,end):
                    terminal = terminal_collection_arrivals(combined[end-2],combined[end-1])
                    for candidate in terminal:
                        candidate['preparation_span_ticks'] = spans[end-2]['span_ticks']
                        candidate['preparation_note_ids'] = by_span[end-2]
                        tick = spans[end-1]['span_ticks'][0]
                        candidate['arrival_tick'] = tick
                        candidate['arrival_note_ids'] = [uid for uid in by_span[end-1] if notes[uid]['onset_tick']==tick]
                    return {'span_ticks':[spans[start]['span_ticks'][0],spans[end-1]['span_ticks'][1]],
                            'note_ids':[uid for ids in by_span[start:end] for uid in ids],
                            'terminal_collection_candidates':terminal}
                def cell_commands(start,coordinate,field):
                    i,track,channel = coordinate
                    span = layers[track,channel][start+i]
                    return Counter((notes[uid]['onset_tick']-span['span_ticks'][0],notes[uid]['midi_key'],notes[uid][field])
                                   for uid in span['note_ids'])
                def equal_cells(coords, pairs, field):
                    return all(cell_commands(selected[a][0],coord,field)==cell_commands(selected[b][0],coord,field)
                               for coord in coords for a,b in pairs)
                axis_a,axis_b = map(set,relation['axis_coordinates'])
                stable = set(profiles[relation['passage_indices'][0]]) - axis_a - axis_b
                axes = []
                for coords, pairs in [(axis_a,[(0,2),(1,3)]),(axis_b,[(0,1),(2,3)])]:
                    axes.append({'coordinates':[{'measure_offset':i,'track':t,'channel':c} for i,t,c in sorted(coords)],
                                 'repeated_state_velocities_equal':equal_cells(coords,pairs,'velocity'),
                                 'repeated_state_key_durations_equal':None if ambiguous else equal_cells(coords,pairs,'key_duration_ticks')})
                yield dict(relation,axes=axes,passages=[occurrence(s,e) for s,e in selected],
                           stable_velocities_equal=equal_cells(stable,[(0,1),(0,2),(0,3)],'velocity'),
                           stable_key_durations_equal=None if ambiguous else equal_cells(stable,[(0,1),(0,2),(0,3)],'key_duration_ticks'),
                           span_ticks=[spans[min(s for s,e in selected)]['span_ticks'][0],spans[max(e for s,e in selected)-1]['span_ticks'][1]],
                           signature=rows[0]['signature'])
