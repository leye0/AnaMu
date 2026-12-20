"""Compare phrase-role evidence in an explicitly chosen metric window."""
from bisect import bisect_left, bisect_right
from fractions import Fraction
from .tonal_relations import collection, tonic_modes
from .cadential_relations import cadential_arrivals


def pattern_relation(a, b, origin_a, origin_b, scale=None):
    """Same relative attack dates and uniform chromatic or diatonic shift."""
    if len(a) != len(b) or len(a) < 2:
        return None
    if any(x['onset_tick']-origin_a != y['onset_tick']-origin_b for x,y in zip(a,b)):
        return None
    keys_a, keys_b = [[n['midi_key'] for n in seq] for seq in (a,b)]
    if len(set(keys_a)) < 2:
        return None
    shifts = {y-x for x,y in zip(keys_a,keys_b)}
    result = {'chromatic_shift':next(iter(shifts)) if len(shifts)==1 else None,
              'diatonic_shift':None,
              'durations_equal':all(x['key_duration_ticks']==y['key_duration_ticks'] for x,y in zip(a,b)),
              'note_ids':[[n['id'] for n in seq] for seq in (a,b)]}
    if scale:
        def degree(key):
            octave, pc = divmod(key,12)
            return octave*len(scale)+scale.index(pc) if pc in scale else None
        da,db = [[degree(k) for k in keys] for keys in (keys_a,keys_b)]
        if None not in da+db:
            shifts = {y-x for x,y in zip(da,db)}
            if len(shifts)==1:
                result['diatonic_shift'] = next(iter(shifts))
    return result if result['chromatic_shift'] is not None or result['diatonic_shift'] is not None else None


def phrase_windows(frames, lines, features, scales, basic_measures=2):
    """Seek 2+2+4-style windows anchored by actual authentic-compatible arrivals.

    The basic-unit length is a search parameter; labels are conditional role
    combinations, not established phrases or a complete Caplin taxonomy.
    """
    if basic_measures < 2:
        raise ValueError('basic unit must contain at least two measures')
    meters = {}
    for event in features['time_signature_events']:
        meters.setdefault(event['tick'],set()).add((event['numerator'],event['denominator']))
    if not meters or any(len(v)!=1 for v in meters.values()):
        return
    changes = sorted(meters)
    dates = [f['span'][0] for f in frames]
    def at(tick):
        i = bisect_right(dates,tick)-1
        return frames[i] if i>=0 and tick<frames[i]['span'][1] else None
    def evidence(frame):
        return {'span_ticks':frame['span'],'keys':frame['keys'],'note_ids':frame['ids']} if frame else None
    for arrival in cadential_arrivals(frames):
        if arrival['relation']!='perfect_authentic_criteria_compatible' or arrival['dominant_quality']!='seventh':
            continue
        final = frames[arrival['arrival_index']]['span'][0]
        mi = bisect_right(changes,final)-1
        if mi<0:
            continue
        origin = changes[mi]
        numerator,denominator = next(iter(meters[origin]))
        if numerator<=0 or denominator<=0:
            continue
        measure = Fraction(4*numerator*features['ticks_per_quarter'],denominator)
        if measure.denominator!=1:
            continue
        unit = int(measure)
        start,end = final-(4*basic_measures-1)*unit,final+unit
        region_end = changes[mi+1] if mi+1<len(changes) else features['end_tick']
        if start<origin or end>region_end or (final-origin)%unit:
            continue
        beginning = at(start)
        middle = at(start+2*basic_measures*unit-1)
        if not beginning or not middle:
            continue
        target = arrival['candidate_tonic_pc']
        modes = tonic_modes(beginning['keys'],target,min(beginning['keys']))
        for mode in sorted(set(modes)&set(arrival['tonic_modes'])):
            scale = sorted(collection(target,scales[mode if mode=='major' else 'natural_minor']))
            middle_pcs = {k%12 for k in middle['keys']}
            dominant = (min(middle['keys'])%12==(target+7)%12 and middle_pcs==collection(target,(7,11,2)))
            tonic = mode in tonic_modes(middle['keys'],target,min(middle['keys']))
            for line,notes in lines.items():
                onsets = [n['onset_tick'] for n in notes]
                def select(a,b):
                    return notes[bisect_left(onsets,a):bisect_left(onsets,b)]
                b1,b2,b3 = [start+i*basic_measures*unit for i in (1,2,3)]
                first,second,third = select(start,b1),select(b1,b2),select(b2,b3)
                if not first or first[0]['onset_tick']!=start:
                    continue
                repeat = pattern_relation(first,second,start,b1,scale)
                restart = pattern_relation(first,third,start,b2,scale)
                frag_a,frag_b = select(b2,b2+unit),select(b2+unit,b2+2*unit)
                prefix = first[:len(frag_a)]
                fragment = None
                if 2<=len(frag_a)<len(first) and prefix[-1]['onset_tick']<start+unit:
                    source = pattern_relation(prefix,frag_a,start,b2,scale)
                    sequence = pattern_relation(frag_a,frag_b,b2,b2+unit,scale)
                    if source and sequence and any(v not in (0,None) for v in (sequence['chromatic_shift'],sequence['diatonic_shift'])):
                        fragment = {'source_prefix':source,'fragment_sequence':sequence,'fragment_attack_count':len(frag_a),
                                    'basic_idea_attack_count':len(first)}
                kind = None
                if repeat and tonic and fragment and not restart:
                    kind = 'sentence_compatible'
                elif dominant and not repeat and restart:
                    kind = 'period_compatible'
                elif dominant and not repeat and not restart and fragment:
                    kind = 'antecedent_continuation_hybrid_compatible'
                if kind:
                    yield {'relation':kind,'span_ticks':[start,end],'source_line':line,'basic_measures':basic_measures,
                           'reference_pc':target,'reference_mode':mode,'initial_support':evidence(beginning),
                           'midpoint_support':evidence(middle),'midpoint_dominant_compatible':dominant,
                           'presentation_repetition':repeat,'second_half_restart':restart,'fragmentation':fragment,
                           'final_arrival':arrival,'final_anchor':evidence(frames[arrival['anchor_index']]),
                           'final_support':evidence(frames[arrival['arrival_index']]),
                           'role_windows_ticks':[[start,b1],[b1,b2],[b2,end]],'formal_function':'not_established'}
