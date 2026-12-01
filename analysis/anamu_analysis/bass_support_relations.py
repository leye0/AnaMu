"""Persistent literal bass pitch and changing upper sonorities."""


def persistent_bass_support(frames, notes):
    """Observe a unique lowest key in one source partition across changes.

    A reattack is not a sustained event; ties in the lowest key interrupt the
    observation. No harmonic pedal function or voice separation is inferred.
    """
    def lowest(frame):
        low = min(frame['keys'])
        matching = [notes[uid] for uid in frame['ids'] if notes[uid]['midi_key']==low]
        return matching[0] if len(matching)==1 else None

    def identity(note):
        return note['track'],note['channel'],note['midi_key']

    def describe(run):
        if not run:
            return None
        first,last = run[0][0],run[-1][0]
        upper_sets, bass_events = [], []
        for frame,note in run:
            uid = note['id']
            if not bass_events or bass_events[-1]['note_id']!=uid:
                bass_events.append({'note_id':uid,'observed_span_ticks':list(frame['span']),
                                    'literal_key_span_ticks':[note['onset_tick'],note['release_tick']]})
            else:
                bass_events[-1]['observed_span_ticks'][1] = frame['span'][1]
            upper_ids = [u for u in frame['ids'] if u!=uid]
            pcs = sorted({notes[u]['midi_key']%12 for u in upper_ids})
            upper_sets.append({'span_ticks':frame['span'],'upper_pitch_classes':pcs,
                               'upper_note_ids':upper_ids,'bass_note_id':uid})
        if len({tuple(u['upper_pitch_classes']) for u in upper_sets if u['upper_pitch_classes']})<2:
            return None
        t,c,k = identity(run[0][1])
        return {'relation':'persistent_lowest_pitch_with_changing_upper_collection',
                'span_ticks':[first['span'][0],last['span'][1]], 'bass_midi_key':k,
                'source_partition':{'track':t,'channel':c},
                'bass_events':bass_events,'upper_sonorities':upper_sets,
                'bass_event_count':len(bass_events),
                'support_type':'one_key_event' if len(bass_events)==1 else 'contiguous_reattacks',
                'pedal_function':'not_established'}

    run = []
    for frame in frames:
        note = lowest(frame)
        if run:
            previous,old = run[-1]
            contiguous = previous['span'][1]==frame['span'][0]
            compatible = note is not None and identity(old)==identity(note) and (
                note['id']==old['id'] or (note['onset_tick']==frame['span'][0] and old['release_tick']==frame['span'][0]))
            if not contiguous or not compatible:
                result = describe(run)
                if result:
                    yield result
                run = []
        if note is not None:
            run.append((frame,note))
    result = describe(run)
    if result:
        yield result
