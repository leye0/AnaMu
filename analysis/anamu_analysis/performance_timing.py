"""Timing distributions and slot-conditioned relations without quantizing events."""
from collections import defaultdict
from fractions import Fraction
from itertools import combinations
from statistics import median
from .rhythmic_relations import nearest_grid
from .phase_trajectories import phase_trajectories
from .grid_projection import grid_resolutions
from .local_performance import clock_for, attach_local


def rational(value):
    value = Fraction(value)
    return [value.numerator, value.denominator]


def distribution(values):
    values = [Fraction(v) for v in values]
    if not values:
        return {'count': 0, 'median_ticks': None, 'median_absolute_ticks': None,
                'median_absolute_deviation_ticks': None, 'range_ticks': None}
    centre = median(values)
    return {'count': len(values), 'median_ticks': rational(centre),
            'median_absolute_ticks': rational(median(abs(v) for v in values)),
            'median_absolute_deviation_ticks': rational(median(abs(v-centre) for v in values)),
            'range_ticks': [rational(min(values)), rational(max(values))]}


def timing_profile(attacks, origin, step, slots_per_bar):
    """Preserve note identity, ties and collisions in a hypothetical grid assignment.

    `attacks` are literal MIDI note observations, including source IDs and keys.
    A unique nearest slot is a geometric correspondence, not intended notation.
    A shared slot is not necessarily simultaneous and is never merged.
    """
    if step <= 0 or slots_per_bar <= 0:
        raise ValueError('positive grid step and bar length required')
    assigned, ties = [], []
    for note in sorted(attacks, key=lambda n: (n['onset_tick'], n['id'])):
        choices = nearest_grid(note['onset_tick'], origin, step)
        event = {'note_id': note['id'], 'onset_tick': note['onset_tick'],
                 'midi_key': note['midi_key'], 'velocity': note['velocity']}
        if len(choices) != 1:
            ties.append(dict(event, choices=[{'slot': i, 'offset_ticks': rational(delta)}
                                             for i, delta in choices]))
        else:
            slot, delta = choices[0]
            assigned.append(dict(event, slot=slot, offset_ticks=rational(delta)))
    by_phase, by_key_slot = defaultdict(list), defaultdict(list)
    for event in assigned:
        by_phase[event['slot'] % slots_per_bar].append(event)
        by_key_slot[(event['midi_key'], event['slot'])].append(event)
    def offsets(events):
        return [Fraction(*e['offset_ticks']) for e in events]
    collisions = [{'midi_key': k, 'slot': slot, 'note_ids': [e['note_id'] for e in events],
                   'distinct_attack_ticks': sorted({e['onset_tick'] for e in events})}
                  for (k, slot), events in sorted(by_key_slot.items()) if len(events) > 1]
    phases = [{'phase_slot': phase, **distribution(offsets(events)),
               'median_velocity': rational(median(Fraction(e['velocity']) for e in events))}
              for phase, events in sorted(by_phase.items())]
    profile = {'attack_count': len(attacks), 'assigned': assigned, 'ambiguous': ties,
               'offset_summary': distribution(offsets(assigned)), 'phase_summaries': phases,
               'same_key_slot_collisions': collisions}
    profile['phase_trajectories'] = phase_trajectories(profile, slots_per_bar)
    return profile


def shared_slot_lags(first, second):
    """Compare only uniquely occupied shared slots, preserving ambiguous exclusions."""
    def index(events):
        out = defaultdict(list)
        for event in events:
            out[event['slot']].append(event)
        return out
    def uncertain(profile):
        out = defaultdict(list)
        for event in profile['ambiguous']:
            for choice in event['choices']:
                out[choice['slot']].append(event['note_id'])
        return out
    a, b = index(first['assigned']), index(second['assigned'])
    uncertain_a, uncertain_b = uncertain(first), uncertain(second)
    pairs, excluded, ambiguous = [], [], []
    for slot in sorted((a.keys() | uncertain_a.keys()) & (b.keys() | uncertain_b.keys())):
        x, y = a.get(slot, []), b.get(slot, [])
        if slot in uncertain_a or slot in uncertain_b:
            ambiguous.append({'slot': slot, 'first_tied_ids': uncertain_a.get(slot, []),
                              'second_tied_ids': uncertain_b.get(slot, []),
                              'first_assigned_ids': [e['note_id'] for e in x],
                              'second_assigned_ids': [e['note_id'] for e in y]})
            continue
        if len(x) != 1 or len(y) != 1:
            excluded.append({'slot': slot, 'first_ids': [e['note_id'] for e in x],
                             'second_ids': [e['note_id'] for e in y]})
            continue
        pairs.append({'slot': slot, 'first_id': x[0]['note_id'], 'second_id': y[0]['note_id'],
                      'lag_ticks': y[0]['onset_tick'] - x[0]['onset_tick']})
    return {'pairs': pairs, 'excluded_multiple_occupancy': excluded,
            'excluded_ambiguous_assignment': ambiguous,
            'lag_summary': distribution(p['lag_ticks'] for p in pairs)}


def performance_timing_observations(features):
    """Sixteenth-grid reference, explicit /4 signature, no instrument inference.

    Raw keys on MIDI channel 9 are separately compared even without GM1;
    this is a source partition only, not a claim about drums or their mapping.
    Other channels retain the track/channel aggregate. Partial tails and
    events nearest a boundary are kept; no extra measure is inferred.
    """
    meters = defaultdict(set)
    for event in features['time_signature_events']:
        meters[event['tick']].add((event['numerator'], event['denominator']))
    if any(len(values) != 1 for values in meters.values()):
        return
    ppq = features['ticks_per_quarter']
    if ppq <= 0:
        return
    step = Fraction(ppq, 4)
    clock = clock_for(features)
    starts = sorted(meters)
    for i, start in enumerate(starts):
        end = starts[i+1] if i+1 < len(starts) else features['end_tick']
        n, d = next(iter(meters[start]))
        if d != 4 or n <= 0 or end <= start:
            continue
        layers = defaultdict(list)
        for note in features['notes']:
            if start <= note['onset_tick'] < end:
                layers[(note['track'], note['channel'])].append(note)
        for (track, channel), notes in sorted(layers.items()):
            profile = timing_profile(notes, start, step, n*4)
            profile['local_dispersion'] = attach_local(profile,start,end,step,n*4,ppq,clock)
            keys, lags = [], []
            if channel == 9:
                key_groups = defaultdict(list)
                for note in notes:
                    key_groups[note['midi_key']].append(note)
                keys = [{'midi_key': k, 'profile': timing_profile(ns, start, step, n*4)}
                        for k, ns in sorted(key_groups.items())]
                for key in keys:
                    key['profile']['local_dispersion'] = attach_local(key['profile'],start,end,step,n*4,ppq,clock)
                for a, b in combinations(keys, 2):
                    relation = shared_slot_lags(a['profile'], b['profile'])
                    if (relation['pairs'] or relation['excluded_multiple_occupancy']
                            or relation['excluded_ambiguous_assignment']):
                        lags.append({'first_key': a['midi_key'], 'second_key': b['midi_key'], **relation})
            yield {'span_ticks': [start, end], 'signature': [n, d],
                   'grid_step_ticks': rational(step), 'grid_origin_tick': start,
                   'source_layer': {'track': track, 'channel': channel},
                   'profile': profile, 'raw_key_profiles': keys, 'raw_key_lags': lags,
                   'competing_grid_resolutions': grid_resolutions(notes, start, ppq)}
