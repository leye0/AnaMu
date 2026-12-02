"""Relative timing of source layers on explicit, complete measure windows."""
from collections import defaultdict
from itertools import combinations


def date_groups(attacks, origin):
    groups = defaultdict(list)
    for attack in attacks:
        groups[attack['onset_tick'] - origin].append(attack['note_id'])
    return [(tick, sorted(ids)) for tick, ids in sorted(groups.items())]


def ordinal_offsets(first, second):
    """Conditional ordered correspondence; not inferred instrumental coupling."""
    if len(first) != len(second) or len(first) < 2:
        return None
    return [dict(first_ids=a[1], second_ids=b[1], first_tick=a[0], second_tick=b[0],
                 offset_ticks=b[0] - a[0]) for a, b in zip(first, second)]


def compare_timing(first, second):
    """Independent translation of each layer vs a common translation of all.

    Matching ordered dates requires equal multiplicities at each date. No
    pitch, velocity, gate, or identity across occurrences is asserted.
    """
    if first.keys() != second.keys() or len(first) < 2:
        return None
    shifts = []
    for key in sorted(first):
        a, b = first[key], second[key]
        pairs = ordinal_offsets(a, b)
        if pairs is None or [len(ids) for _, ids in a] != [len(ids) for _, ids in b]:
            return None
        offsets = [p['offset_ticks'] for p in pairs]
        uniform = offsets[0] if len(set(offsets)) == 1 else None
        shifts.append({'source_layer': list(key), 'offset_ticks': offsets,
                       'uniform_shift_ticks': uniform, 'correspondences': pairs})
    values = [s['uniform_shift_ticks'] for s in shifts]
    if all(v == 0 for v in values):
        return None
    if None in values:
        kind = 'nonuniform_layer_displacement'
    elif len(set(values)) == 1:
        kind = 'common_translation'
    else:
        kind = 'differential_translation'
    return {'relation': kind, 'layer_shifts': shifts,
            'internal_offsets_preserved': kind == 'common_translation' if None not in values else None}


def timing_state(layers):
    return tuple((key, tuple((t, len(ids)) for t, ids in groups))
                 for key, groups in sorted(layers.items()))


def interlayer_observations(rows):
    """Use the existing rhythmic profiles, never infer measure or layer identity."""
    bars = defaultdict(dict)
    for row in rows:
        layer = row['source_layer']
        # -1 denotes a track/channel aggregate, never a percussion key.
        key = (layer['track'], layer['channel'],
               -1 if layer['gm_percussion_key'] is None else layer['gm_percussion_key'])
        span = tuple(row['span_ticks'])
        bars[(row['meter_anchor_tick'], span)][key] = date_groups(row['attacks'], span[0])
    previous = None
    seen = {}
    initial = None
    for (anchor, span), layers in sorted(bars.items()):
        if previous is None or previous[0] != anchor or previous[1][1] != span[0]:
            previous, seen = None, {}
            initial = (span, layers)
        for ka, kb in combinations(sorted(layers), 2):
            pairs = ordinal_offsets(layers[ka], layers[kb])
            if pairs is not None:
                yield {'kind': 'ordered_layer_lag', 'span_ticks': list(span),
                       'source_layers': [list(ka), list(kb)], 'correspondences': pairs,
                       'offset_ticks': [p['offset_ticks'] for p in pairs]}
        state = timing_state(layers)
        if previous is not None:
            old = previous[2]
            relation = compare_timing(old, layers)
            if relation is not None:
                yield dict(relation, kind='layer_timing_change', span_ticks=[previous[1][0], span[1]],
                           reference_kind='previous_measure', reference_span_ticks=list(previous[1]),
                           current_span_ticks=list(span))
            if (state != timing_state(old) and timing_state(old) != timing_state(initial[1])
                    and state != timing_state(initial[1])):
                baseline = compare_timing(initial[1], layers)
                if baseline is not None:
                    yield dict(baseline, kind='layer_timing_change', span_ticks=[initial[0][0], span[1]],
                               reference_kind='initial_measure', reference_span_ticks=list(initial[0]),
                               current_span_ticks=list(span))
            if state != timing_state(old) and state in seen and len(layers) >= 2:
                old_span, old_layers = seen[state]
                yield {'kind': 'layer_timing_return', 'span_ticks': [old_span[0], span[1]],
                       'reference_span_ticks': list(old_span), 'current_span_ticks': list(span),
                       'source_layers': [list(k) for k in sorted(layers)],
                       'reference_attack_ids': [ids for groups in old_layers.values() for _, ids in groups],
                       'current_attack_ids': [ids for groups in layers.values() for _, ids in groups]}
        seen[state] = (span, layers)
        previous = anchor, span, layers
