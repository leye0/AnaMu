"""Evidence of additive grouping, onsets and accent tiers on explicit grids."""
from collections import defaultdict
from fractions import Fraction
from .rhythmic_relations import group_starts


def observed_groupings(slots):
    """Recover all supported tier cuts without enumerating arbitrary partitions.

    A cell has at least two units. A sparse onset pattern proposes starts,
    not the absence of other appuis. Empty slots remain unobserved, not weak.
    """
    occupied = {i for i, values in enumerate(slots) if values}
    if 0 not in occupied or len(occupied) < 2:
        return []
    count = len(slots)
    missing = sorted(set(range(count)) - occupied)
    result = []

    def add(starts, basis, **extra):
        positions = sorted(starts)
        if len(positions) < 2 or positions[0] != 0:
            return
        groups = [b-a for a,b in zip(positions, positions[1:]+[count])]
        if min(groups) < 2:
            return
        result.append({'groups':groups, 'basis':basis, 'group_starts':positions,
                       'unobserved_slots':missing, **extra})

    if missing:
        add(occupied, 'attack_positions')
    # Any strict split has a threshold equal to a minimum of a strong slot.
    minima = {i:min(slots[i]) for i in occupied}
    maxima = {i:max(slots[i]) for i in occupied}
    for threshold in sorted(set(minima.values()), reverse=True):
        strong = {i for i in occupied if minima[i] >= threshold}
        weak = occupied - strong
        if not weak or max(maxima[i] for i in weak) >= threshold:
            continue
        add(strong, 'observed_velocity_tiers' if missing else 'separated_velocity_tiers',
            group_start_min=threshold, other_max=max(maxima[i] for i in weak))
    return sorted(result, key=lambda r:(r['groups'],r['basis']))


def accent_grid_profiles(row):
    """Eighth and compatible quarter grids; no quantization or filled rests."""
    slots = row['velocity_slots']
    unit = row['grid_unit_ticks']
    grids = [(unit, slots)]
    if row['signature'][1] == 4 and len(slots) % 2 == 0 and not any(slots[1::2]) and row['on_grid']:
        grids.append((2*unit, slots[::2]))
    for step, values in grids:
        if len(values) < 4 or not any(values):
            continue
        start = row['span_ticks'][0]
        readings = observed_groupings(values)
        off_grid = [a['note_id'] for a in row['attacks'] if (a['onset_tick']-start)%step]
        yield {'span_ticks':row['span_ticks'], 'signature':row['signature'],
               'source_layer':row['source_layer'], 'grid_ticks':step,
               'relative_dates':sorted(a['onset_tick']-start for a in row['attacks']),
               'velocity_slots':values, 'supported_groupings':readings,
               'occupied_slots':sum(bool(v) for v in values),
               'fully_occupied':all(values), 'off_grid_note_ids':off_grid,
               'note_ids':[a['note_id'] for a in row['attacks']]}


def compare_grouping_profiles(before, after):
    """Hold the tick-level surface invariant and compare supported groupings."""
    if (before['off_grid_note_ids'] or after['off_grid_note_ids'] or
            before['source_layer'] != after['source_layer'] or
            before['span_ticks'][1] != after['span_ticks'][0] or
            before['grid_ticks'] != after['grid_ticks'] or
            before['relative_dates'] != after['relative_dates'] or
            len(before['velocity_slots']) != len(after['velocity_slots'])):
        return None
    old = {tuple(r['groups']) for r in before['supported_groupings']}
    new = {tuple(r['groups']) for r in after['supported_groupings']}
    if old == new:
        return None
    alternatives = []
    for a in sorted(old):
        for b in sorted(new):
            if a == b:
                continue
            x, y = set(group_starts(a)), set(group_starts(b))
            ratio = Fraction(len(b),len(a))
            alternatives.append({'before_groups':list(a),'after_groups':list(b),
                                 'common_group_starts':sorted(x & y),
                                 'lost_group_starts':sorted(x-y), 'new_group_starts':sorted(y-x),
                                 'group_count_ratio':[ratio.numerator,ratio.denominator],
                                 'binary_ternary_exchange':(set(a)=={2} and set(b)=={3}) or
                                                           (set(a)=={3} and set(b)=={2})})
    return {'kind':'metric_grouping_change','span_ticks':[before['span_ticks'][0],after['span_ticks'][1]],
            'boundary_tick':after['span_ticks'][0], 'signature_changed':before['signature']!=after['signature'],
            'change_type':('alternatives_changed' if old & new else 'regrouping') if old and new else
                          'support_lost' if old else 'support_gained',
            'retained_groupings':[list(g) for g in sorted(old & new)],
            'before':before,'after':after,'reading_pairs':alternatives}


def metric_grouping_observations(rows):
    """Compare contiguous observations of the same source, even at meter changes."""
    previous = {}
    for row in rows:
        for profile in accent_grid_profiles(row):
            source = profile['source_layer']
            key = (source['track'],source['channel'],source['gm_percussion_key'],profile['grid_ticks'])
            if key in previous:
                relation = compare_grouping_profiles(previous[key],profile)
                if relation:
                    yield relation
            previous[key] = profile


def metric_grouping_context(rows):
    """Compare layer candidates in ticks, preserving distinct grids and evidence.

    A layer without an evidenced grouping is not a conflicting layer. A common
    reading does not settle perception, and disjoint candidate sets do not
    establish polymeter. Only fully occupied strict tiers or onset patterns
    contribute; sparse tiers remain visible in profiles but not this comparison.
    """
    bars = defaultdict(dict)
    for row in rows:
        source = row['source_layer']
        key = (source['track'],source['channel'],source['gm_percussion_key'])
        for profile in accent_grid_profiles(row):
            if profile['off_grid_note_ids']:
                continue
            for reading in profile['supported_groupings']:
                if reading['basis'] == 'observed_velocity_tiers':
                    continue
                starts = tuple(i*profile['grid_ticks'] for i in reading['group_starts'])
                bars[tuple(profile['span_ticks'])].setdefault(key,[]).append(
                    {'starts_ticks':list(starts),'grid_ticks':profile['grid_ticks'],
                     'reading':reading,'note_ids':profile['note_ids']})
    for span, layers in sorted(bars.items()):
        if len(layers)<2:
            continue
        sets = {key:{tuple(r['starts_ticks']) for r in readings} for key,readings in layers.items()}
        common = set.intersection(*sets.values())
        from itertools import combinations
        pairs = []
        for a,b in combinations(sets,2):
            relations = set()
            for x in sets[a]:
                for y in sets[b]:
                    sx,sy = set(x),set(y)
                    relations.add('equal' if sx==sy else 'nested' if sx<sy or sy<sx else 'non_nested')
            pairs.append({'source_layers':[list(a),list(b)],'possible_relations':sorted(relations)})
        yield {'kind':'metric_grouping_context','span_ticks':list(span),
               'common_supported_starts_ticks':[list(s) for s in sorted(common)],
               'relation':'common_candidate' if common else 'no_common_supported_candidate',
               'pairwise_relations':pairs,
               'layers':[{'source_layer':list(key),'candidates':readings} for key,readings in layers.items()]}
