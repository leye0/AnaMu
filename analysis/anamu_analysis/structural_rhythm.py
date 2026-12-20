"""Conditional preparation contrasts and recurrence above the measure."""
from collections import defaultdict
from .hypermeter import hypermetric_observations
from .arrival_relations import arrival_observations
from .tempo_relations import TempoClock
from .tempo_observations import event_groups


def bar_signature(notes, start):
    return tuple(sorted((n['onset_tick']-start, n['track'], n['channel'],
                         n['midi_key'], n['velocity']) for n in notes))


def measure_sequences(spans, notes):
    """Keep full, contiguous equal-signature measures, including empty bars."""
    ordered = sorted(notes, key=lambda n: n['onset_tick'])
    cursor, region = 0, []
    for span in spans:
        start, end = span['span_ticks']
        if region and (span['partial'] or region[-1][0]['span_ticks'][1] != start
                       or region[-1][0]['signature'] != span['signature']):
            yield region
            region = []
        while cursor < len(ordered) and ordered[cursor]['onset_tick'] < start:
            cursor += 1
        j = cursor
        while j < len(ordered) and ordered[j]['onset_tick'] < end:
            j += 1
        if not span['partial']:
            region.append((span, ordered[cursor:j]))
        cursor = j
    if region:
        yield region


def preparation_profile(notes, start, end, all_notes, gates_reliable):
    half = (start+end)/2
    halves = [[n for n in notes if n['onset_tick'] < half],
              [n for n in notes if n['onset_tick'] >= half]]
    previous = [n for n in all_notes if n['onset_tick'] < end]
    gap = None
    if gates_reliable and previous and all(n['release_tick'] is not None for n in previous):
        gap = max(0, end-max(n['release_tick'] for n in previous))
    return {'span_ticks': [start, end], 'attack_ids': [n['id'] for n in notes],
            'half_attack_counts': [len(h) for h in halves],
            'half_distinct_dates': [len({n['onset_tick'] for n in h}) for h in halves],
            'last_attack_gap_ticks': end-max(n['onset_tick'] for n in notes) if notes else None,
            'key_inactive_before_arrival_ticks': gap}


def preparation_contrasts(region, all_notes, gates_reliable):
    """Two equal attack-command bars following distinct preceding commands.

    The first continuation bar must start on its boundary and differ from
    the next. Equality is literal attack date/key/layer/velocity only.
    """
    signatures = [bar_signature(ns, s['span_ticks'][0]) for s, ns in region]
    groups = defaultdict(list)
    for i in range(1, len(region)-1):
        a, b = signatures[i:i+2]
        if a and a[0][0] == 0 and b and a != b:
            groups[(a, b)].append(i)
    for positions in groups.values():
        if len({signatures[i-1] for i in positions}) < 2:
            continue
        # Extend the demonstrated equality up to the earliest divergent bar,
        # next selected entry or end. Do not count beyond available evidence.
        max_bars = min([len(region)-positions[-1]] + [b-a for a,b in zip(positions,positions[1:])])
        equal_bars = 0
        for offset in range(max_bars):
            if len({signatures[i+offset] for i in positions}) != 1:
                break
            equal_bars += 1
        occurrences = []
        for i in positions:
            prep, ns = region[i-1]
            arrival, attacks = region[i]
            start, end = prep['span_ticks']
            next_end = region[i+equal_bars-1][0]['span_ticks'][1]
            occurrences.append({'arrival_tick': end, 'continuation_span_ticks': [end, next_end],
                                'arrival_attack_ids': [n['id'] for n in attacks if n['onset_tick']==end],
                                'continuation_attack_ids': [n['id'] for _, notes in region[i:i+equal_bars] for n in notes],
                                'preparation': preparation_profile(ns, start, end, all_notes, gates_reliable)})
        yield {'kind': 'rhythmic_preparation_contrast', 'equal_continuation_measures':equal_bars,
               'span_ticks': [occurrences[0]['preparation']['span_ticks'][0],
                              occurrences[-1]['continuation_span_ticks'][1]],
               'occurrences': occurrences}


def recurring_measure_profiles(region, periods=(2, 3, 4)):
    """Runs of identical nonempty layer attack-date multisets at fixed bar steps.

    Empty ensemble measures break runs. Consecutive occurrences of a profile
    must be spaced by the candidate period, not silently skipped. A run is
    evidence for recurrence, not for a heard hypermetric downbeat.
    """
    groups = defaultdict(list)
    segment = 0
    for i, (span, notes) in enumerate(region):
        if not notes:
            segment += 1
            continue
        start = span['span_ticks'][0]
        layers = defaultdict(list)
        for n in notes:
            layers[(n['track'], n['channel'])].append(n)
        for layer, ns in layers.items():
            pattern = tuple(sorted(n['onset_tick']-start for n in ns))
            groups[(segment, layer, pattern)].append((i, ns))
    for (_, layer, pattern), entries in sorted(groups.items()):
        for period in periods:
            j = 0
            while j < len(entries)-1:
                k = j
                while k+1 < len(entries) and entries[k+1][0]-entries[k][0] == period:
                    k += 1
                if k-j >= 2:
                    run = entries[j:k+1]
                    first, last = run[0][0], run[-1][0]
                    yield {'kind': 'measure_period_recurrence', 'source_layer': list(layer),
                           'period_measures': period, 'relative_attack_ticks': list(pattern),
                           'span_ticks': [region[first][0]['span_ticks'][0], region[last][0]['span_ticks'][1]],
                           'occurrences': [{'measure_span_ticks': region[i][0]['span_ticks'],
                                            'note_ids': [n['id'] for n in ns]} for i, ns in run],
                           'next_same_profile_span_ticks': region[entries[k+1][0]][0]['span_ticks'] if k+1<len(entries) else None}
                j = max(j+1, k)


def structural_rhythm_observations(features):
    from .percussion_relations import measure_grid, gate_evidence_available
    spans=measure_grid(features)
    reliable=gate_evidence_available(features)
    tempos=event_groups(features["tempo_events"],("microseconds_per_quarter",))
    clock=TempoClock(features["ticks_per_quarter"],[(t,rs[0]["microseconds_per_quarter"]) for t,rs in tempos.items()]) if tempos is not None and features["ticks_per_quarter"]>0 else None
    yield from arrival_observations(spans,features["notes"],clock,reliable)
    for region in measure_sequences(spans, features['notes']):
        yield from preparation_contrasts(region, features['notes'], gate_evidence_available(features))
        yield from recurring_measure_profiles(region)
        yield from hypermetric_observations(region)
