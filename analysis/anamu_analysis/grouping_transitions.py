"""Accent regrouping at a shared surface grid, independent of meter labels."""
from fractions import Fraction
from .rhythmic_relations import accent_relations, group_starts


def accent_grid_profiles(row):
    """Separate fully occupied eighth and quarter grids from sparse evidence.

    A quarter-grid profile is available only if every quarter is attacked
    and no intervening eighth is attacked. Equal velocities do not supply
    differential accent evidence, even if the signature supplies a grid.
    """
    if not row['on_grid']:
        return
    slots = row['velocity_slots']
    unit = row['grid_unit_ticks']
    grids = [(unit, slots)]
    if row['signature'][1] == 4 and len(slots) % 2 == 0 and not any(slots[1::2]):
        grids.append((2*unit, slots[::2]))
    for step, values in grids:
        if not 5 <= len(values) <= 12 or not all(values):
            continue
        readings = [r for r in accent_relations(values) if r['basis']=='separated_velocity_tiers']
        start = row['span_ticks'][0]
        yield {'span_ticks':row['span_ticks'], 'signature':row['signature'],
               'source_layer':row['source_layer'], 'grid_ticks':step,
               'relative_dates':sorted(a['onset_tick']-start for a in row['attacks']),
               'velocity_slots':values, 'supported_groupings':readings,
               'note_ids':[a['note_id'] for a in row['attacks']]}


def compare_grouping_profiles(before, after):
    """Hold the tick-level surface invariant and compare supported groupings.

    Multiple supported readings remain alternatives, and a uniform profile
    is not evidence of absent meter. No physical tempo equality is inferred.
    """
    if (before['source_layer'] != after['source_layer'] or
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
            'change_type':'regrouping' if old and new else 'support_lost' if old else 'support_gained',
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
