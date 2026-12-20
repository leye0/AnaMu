"""Bounded 6/4 resolution paths on explicit source lines, not inferred voices."""


def resolution_trace(segment, start, max_following=8):
    """Compare each 4/6 line with its original pitch over contiguous frames.

    A constant registered bass needs at least one original source line to
    remain at that pitch; doubling, reattack and event continuity are separate.
    Stop at a gap, change of lowest key, loss of bass correspondence or an
    ambiguous line map. The finite horizon is a search limit, not a musical law.
    """
    origin = segment[start]
    lines = origin.get('lines')
    if not lines or not origin['keys']:
        return None
    bass = min(origin['keys'])
    intervals = {line: (p-bass)%12 for line,p in lines.items()}
    if set(intervals.values()) not in ({0,5,8}, {0,5,9}):
        return None
    supports = {line for line,p in lines.items() if p==bass}
    subjects = {line: p for line,p in lines.items() if intervals[line] in (5,8,9)}
    histories = {line: [] for line in subjects}
    frames = [origin]
    bass_history = []
    completed = None
    stop = 'end_of_segment'
    for i in range(start+1, min(len(segment),start+1+max_following)):
        f = segment[i]
        if frames[-1]['span'][1] != f['span'][0]:
            stop = 'gap'; break
        if not f['keys'] or min(f['keys']) != bass:
            stop = 'lowest_key_changed'; break
        current = f.get('lines')
        if not current:
            stop = 'ambiguous_source_lines'; break
        supports &= {line for line,p in current.items() if p==bass}
        if not supports:
            stop = 'original_bass_lines_lost'; break
        if not subjects.keys() <= current.keys():
            stop = 'upper_line_missing'; break
        frames.append(f)
        prev_ids = frames[-2].get('line_note_ids') or {}
        ids = f.get('line_note_ids') or {}
        bass_history.append({'span_ticks':f['span'], 'support_lines':sorted(supports),
            'same_event_lines':sorted(line for line in supports if line in ids and ids[line]==prev_ids.get(line))})
        for line,p in subjects.items():
            q = current[line]
            delta = q-p
            targets = (-1,-2) if intervals[line]==5 else (7-intervals[line],)
            status = ('at_origin' if delta==0 else 'expected_descent' if delta in targets else 'other_departure')
            histories[line].append({'span_ticks':f['span'], 'pitch':q, 'delta_from_origin':delta,
                'status':status, 'event_id':ids.get(line), 'same_event_as_previous':line in ids and ids[line]==prev_ids.get(line)})
        # No extrapolation through an intervening departure or a departure
        # after resolution. A line must remain settled once it has arrived.
        resolved = {}
        for line,h in histories.items():
            first = next((j for j,x in enumerate(h) if x['status']!='at_origin'),None)
            if first is not None and all(x['status']=='expected_descent' and x['pitch']==h[first]['pitch'] for x in h[first:]):
                resolved[line] = h[first]['span_ticks'][0]
        kinds = {intervals[line]==5 for line in resolved}
        classes = {(p-bass)%12 for p in f['keys']}
        if kinds=={False,True} and classes in ({0,3,7},{0,4,7},{0,4,7,10}):
            completed = {'resolution_tick':f['span'][0], 'resolved_line_ticks':resolved,
                'timing':'simultaneous' if len(set(resolved.values()))==1 else 'staggered',
                'fourth_to_third_lines':sorted(line for line in resolved if intervals[line]==5),
                'sixth_to_fifth_lines':sorted(line for line in resolved if intervals[line]!=5),
                'destination_intervals':sorted(classes)}
            stop = 'compatible_destination_reached'; break
    else:
        if start+1+max_following < len(segment):
            stop = 'search_horizon'
    if len(frames)==1:
        return None
    return {'origin_span_ticks':origin['span'], 'span_ticks':[origin['span'][0],frames[-1]['span'][1]],
            'bass_key':bass, 'initial_bass_lines':sorted(line for line,p in lines.items() if p==bass),
            'bass_history':bass_history, 'upper_line_histories':histories,
            'completed':completed, 'stop_reason':stop,
            'evidence':[{'span_ticks':f['span'],'active_note_ids':f['ids'], 'midi_keys':f['keys'],
                         'pitches_by_source_line':f['lines']} for f in frames],
            'function':'not_established'}
