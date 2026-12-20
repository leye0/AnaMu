"""Persistent literal bass pitch and changing upper sonorities."""
from collections import Counter


def _identity(note):
    return note['track'], note['channel'], note['midi_key']


def persistent_bass_support(frames, notes):
    """Observe a unique lowest key in one source partition across changes.

    A reattack is not a sustained event; ties in the lowest key interrupt the
    observation. No harmonic pedal function or voice separation is inferred.
    """
    def lowest(frame):
        low = min(frame['keys'])
        matching = [notes[uid] for uid in frame['ids'] if notes[uid]['midi_key'] == low]
        return matching[0] if len(matching) == 1 else None

    def identity(note):
        return note['track'], note['channel'], note['midi_key']

    def describe(run):
        if not run:
            return None
        first, last = run[0][0], run[-1][0]
        upper_sets, bass_events = [], []
        for frame, note in run:
            uid = note['id']
            if not bass_events or bass_events[-1]['note_id'] != uid:
                bass_events.append({'note_id': uid, 'observed_span_ticks': list(frame['span']),
                                    'literal_key_span_ticks': [note['onset_tick'], note['release_tick']]})
            else:
                bass_events[-1]['observed_span_ticks'][1] = frame['span'][1]
            upper_ids = [u for u in frame['ids'] if u != uid]
            pcs = sorted({notes[u]['midi_key'] % 12 for u in upper_ids})
            upper_sets.append({'span_ticks': frame['span'], 'upper_pitch_classes': pcs,
                               'upper_note_ids': upper_ids, 'bass_note_id': uid})
        if len({tuple(u['upper_pitch_classes']) for u in upper_sets if u['upper_pitch_classes']}) < 2:
            return None
        t, c, k = identity(run[0][1])
        return {'relation': 'persistent_lowest_pitch_with_changing_upper_collection',
                'span_ticks': [first['span'][0], last['span'][1]], 'bass_midi_key': k,
                'source_partition': {'track': t, 'channel': c},
                'bass_events': bass_events, 'upper_sonorities': upper_sets,
                'bass_event_count': len(bass_events),
                'support_type': 'one_key_event' if len(bass_events) == 1 else 'contiguous_reattacks',
                'pedal_function': 'not_established'}

    run = []
    for frame in frames:
        note = lowest(frame)
        if run:
            previous, old = run[-1]
            contiguous = previous['span'][1] == frame['span'][0]
            compatible = note is not None and identity(old) == identity(note) and (
                note['id'] == old['id'] or (note['onset_tick'] == frame['span'][0] and old['release_tick'] == frame['span'][0]))
            if not contiguous or not compatible:
                result = describe(run)
                if result:
                    yield result
                run = []
        if note is not None:
            run.append((frame, note))
    result = describe(run)
    if result:
        yield result


def persistent_interior_support(frames, notes):
    """Observe a non-lowest recorded key held/reattacked across changing others.

    Generalises persistent_bass_support beyond the unique lowest key: the same
    absolute key in the same source partition (track/channel), held as one event
    or as explicitly contiguous reattacks, while the other active keys change
    collection at least twice. The candidate key must be unique for its source
    partition in every frame and strictly above the lowest active key, so an
    equality at the bottom or an overlapping same-key event in that partition
    interrupts instead of inventing a single support. Frame contiguity is
    required at every step: no continuity is invented across a silence. Ranks
    reuse the voice_support convention against the other active keys
    (bass, inner, upper, shared_extreme). No pedal function, voice separation or
    sustain-pedal rendering is inferred.
    """
    def candidates(frame):
        by_identity = {}
        for uid in frame['ids']:
            note = notes[uid]
            by_identity.setdefault(_identity(note), []).append(note)
        lowest_key = min(frame['keys'])
        return {ident: group[0] for ident, group in by_identity.items()
                if len(group) == 1 and group[0]['midi_key'] > lowest_key}

    def describe(run):
        if not run:
            return None
        phases, events = [], []
        for frame, note in run:
            uid = note['id']
            if not events or events[-1]['note_id'] != uid:
                events.append({'note_id': uid, 'observed_span_ticks': list(frame['span']),
                               'literal_key_span_ticks': [note['onset_tick'], note['release_tick']]})
            else:
                events[-1]['observed_span_ticks'][1] = frame['span'][1]
            other_ids = [u for u in frame['ids'] if u != uid]
            other_keys = [notes[u]['midi_key'] for u in other_ids]
            key = note['midi_key']
            rank = ('bass' if key < min(other_keys) else 'upper' if key > max(other_keys)
                    else 'shared_extreme' if key in (min(other_keys), max(other_keys)) else 'inner')
            phases.append({'span_ticks': list(frame['span']), 'support_note_id': uid,
                           'register_role': rank, 'other_note_ids': other_ids,
                           'other_pitch_classes': sorted({k % 12 for k in other_keys}),
                           'other_midi_keys': sorted(other_keys)})
        collections = {tuple(p['other_pitch_classes']) for p in phases if p['other_pitch_classes']}
        if len(collections) < 2:
            return None
        t, c, k = _identity(run[0][1])
        role_ticks = Counter()
        for phase in phases:
            role_ticks[phase['register_role']] += phase['span_ticks'][1] - phase['span_ticks'][0]
        return {'relation': 'persistent_interior_pitch_with_changing_other_collection',
                'span_ticks': [run[0][0]['span'][0], run[-1][0]['span'][1]],
                'support_midi_key': k, 'source_partition': {'track': t, 'channel': c},
                'support_events': events, 'support_event_count': len(events),
                'support_type': 'one_key_event' if len(events) == 1 else 'contiguous_reattacks',
                'phases': phases, 'register_role_ticks': dict(role_ticks),
                'other_collection_count': len(collections),
                'pedal_function': 'not_established'}

    runs = {}
    results = []
    for frame in frames:
        current = candidates(frame)
        for ident in list(runs):
            previous, old = runs[ident][-1]
            contiguous = previous['span'][1] == frame['span'][0]
            note = current.get(ident)
            compatible = note is not None and (
                note['id'] == old['id']
                or (note['onset_tick'] == frame['span'][0] and old['release_tick'] == frame['span'][0]))
            if not contiguous or not compatible:
                result = describe(runs.pop(ident))
                if result:
                    results.append(result)
        for ident, note in current.items():
            runs.setdefault(ident, []).append((frame, note))
    for run in runs.values():
        result = describe(run)
        if result:
            results.append(result)
    results.sort(key=lambda r: (r['span_ticks'][0], r['span_ticks'][1],
                                r['source_partition']['track'], r['source_partition']['channel'],
                                r['support_midi_key']))
    yield from results
