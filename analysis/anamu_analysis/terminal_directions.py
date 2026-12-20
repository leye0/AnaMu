"""Terminal dominant shapes and the direction of explicit pitch anchors."""
from fractions import Fraction
from itertools import combinations
from .tonal_relations import collection, dominant_roots
from .voice_leading import step


def monotonic_tail(events):
    """Retain repeated attacks and the maximal final non-reversing direction."""
    if len(events)<2:
        return None
    moves = [b['midi_key']-a['midi_key'] for a,b in zip(events,events[1:])]
    direction = 0
    start = len(events)-1
    for i in range(len(moves)-1,-1,-1):
        d = moves[i]
        if d and direction and d*direction<0:
            break
        if d:
            direction = 1 if d>0 else -1
        start = i
    if not direction:
        return None
    chosen = events[start:]
    intervals = moves[start:]
    return {'direction':'ascending' if direction>0 else 'descending',
            'events':[{'note_id':n['id'],'tick':n['onset_tick'],'midi_key':n['midi_key']} for n in chosen],
            'moves_semitones':intervals,'all_nonzero_moves_stepwise':all(step(d) for d in intervals if d),
            'nonzero_moves':sum(bool(d) for d in intervals)}


def upper_attack_suffix(frames, notes):
    """Unique highest active event; reset at ambiguity or exposure without attack."""
    result = []
    previous = None
    for frame in frames:
        high = max(frame['keys'])
        top = [notes[uid] for uid in frame['ids'] if notes[uid]['midi_key']==high]
        if len(top)!=1:
            result,previous = [],None
            continue
        note = top[0]
        if note['id']==previous:
            continue
        previous = note['id']
        if note['onset_tick']!=frame['span'][0]:
            result = []
            continue
        result.append(note)
    return result


def measure_tail(end, next_activity, signatures, ppq):
    """Observed key inactivity up to the next encoded bar boundary, if available."""
    prior = [s for s in signatures if s['tick']<end]
    if not prior or ppq<=0:
        return None
    origin = max(s['tick'] for s in prior)
    values = {(s['numerator'],s['denominator']) for s in prior if s['tick']==origin}
    if len(values)!=1:
        return None
    numerator,denominator = next(iter(values))
    if numerator<=0 or denominator<=0:
        return None
    length = Fraction(4*numerator*ppq,denominator)
    position = Fraction(end-origin)/length
    ceiling = -(-position.numerator//position.denominator)
    boundary = origin+ceiling*length
    if boundary.denominator!=1 or boundary>next_activity or any(end<=s['tick']<boundary for s in signatures):
        return None
    return int(boundary-end)


def terminal_dominant_contexts(segments, notes, end_tick, signatures, ppq):
    """Terminal complete root-position major triad after an earlier target triad.

    The final frame must be complete. A segment boundary is literal key
    inactivity, not a phrase boundary or proof of a half cadence.
    """
    for i,frames in enumerate(segments):
        if not frames:
            continue
        last = frames[-1]
        end = last['span'][1]
        next_activity = segments[i+1][0]['span'][0] if i+1<len(segments) else end_tick
        if next_activity<=end:
            continue
        for root,quality in dominant_roots(last['keys']):
            if quality!='triad' or min(last['keys'])%12!=root:
                continue
            target = (root+5)%12
            for mode,third in [('major',4),('minor',3)]:
                triad = collection(target,(0,third,7))
                anchors = [f for f in frames[:-1] if min(f['keys'])%12==target
                           and {k%12 for k in f['keys']}==triad]
                if not anchors:
                    continue
                tail = monotonic_tail(upper_attack_suffix(frames,notes))
                yield {'relation':'terminal_dominant_direction_candidate',
                       'segment_span_ticks':[frames[0]['span'][0],end],
                       'dominant_root_pc':root,'reference_target_pc':target,'reference_mode':mode,
                       'reference_anchors':[{'span_ticks':f['span'],'keys':f['keys'],'note_ids':f['ids']} for f in anchors],
                       'terminal_span_ticks':last['span'],'terminal_keys':last['keys'],'terminal_note_ids':last['ids'],
                       'upper_attack_trajectory':tail,'key_inactivity_ticks':next_activity-end,
                       'key_inactivity_to_measure_end_ticks':measure_tail(end,next_activity,signatures,ppq),
                       'no_later_pitched_activity':i+1==len(segments),'half_cadence':'not_established'}


def contrasting_terminal_directions(contexts):
    """Same literal terminal keys and candidate reference, opposite directions."""
    for a,b in combinations(contexts,2):
        if (a['terminal_keys'],a['reference_target_pc'],a['reference_mode'])!=(b['terminal_keys'],b['reference_target_pc'],b['reference_mode']):
            continue
        x,y = a['upper_attack_trajectory'],b['upper_attack_trajectory']
        if not x or not y or x['direction']==y['direction']:
            continue
        yield {'relation':'same_terminal_dominant_contrasting_directions',
               'first':a,'second':b,'span_ticks':[a['segment_span_ticks'][0],b['segment_span_ticks'][1]],
               'same_terminal_key_inactivity_to_measure_end':a['key_inactivity_to_measure_end_ticks'] is not None
                   and a['key_inactivity_to_measure_end_ticks']==b['key_inactivity_to_measure_end_ticks'],
               'phrase_function':'not_established'}
