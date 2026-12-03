"""Competing pulse levels on explicit measure windows, without tactus inference."""
from collections import defaultdict
from fractions import Fraction


def phase_levels(length, attacks, periods):
    """Return anchored and observed-phase grids with independent evidence axes.

    An occupied coarse grid can be only a subset of a finer attack stream.
    Coverage of all expected points must not be confused with all attacks
    lying on that grid. Phases are literal residues, not fitted onsets.
    """
    by_tick = defaultdict(list)
    for attack in attacks:
        by_tick[attack['relative_tick']].append(attack)
    dates = set(by_tick)
    for period in sorted(set(periods)):
        if period <= 0 or length % period or length // period < 2:
            continue
        for phase in sorted({0, *(t % period for t in dates)}):
            expected = set(range(phase, length, period))
            hits = dates & expected
            if not hits and phase != 0:
                continue
            rest = dates - expected
            strong = [a['velocity'] for t in hits for a in by_tick[t]]
            weak = [a['velocity'] for t in rest for a in by_tick[t]]
            tier = bool(strong and weak and min(strong) > max(weak))
            yield {'period_ticks':period, 'phase_ticks':phase,
                   'expected_count':len(expected), 'observed_count':len(hits),
                   'missing_ticks':sorted(expected-hits), 'between_grid_ticks':sorted(rest),
                   'complete_grid':hits==expected, 'all_attacks_on_grid':not rest,
                   'strict_velocity_tier':tier,
                   'grid_note_ids':[a['note_id'] for t in sorted(hits) for a in by_tick[t]],
                   'between_grid_note_ids':[a['note_id'] for t in sorted(rest) for a in by_tick[t]]}


def pulse_level_profile(row, ppq):
    """Compare finite conventional/circular levels and supported group durations."""
    start,end = row['span_ticks']
    length = end-start
    attacks = [dict(a, relative_tick=a['onset_tick']-start) for a in row['attacks']]
    # Explicit binary/ternary subdivisions and all integer divisions of the
    # observed measure into 2..12 equal intervals. No fit or quantization.
    periods = {int(p) for p in (Fraction(ppq,2), Fraction(ppq), Fraction(3*ppq,2),
                                *(Fraction(length,n) for n in range(2,13))) if p.denominator==1}
    # Preserve exact circular levels even beyond the bounded candidate count.
    dates = sorted({a['relative_tick'] for a in attacks})
    if len(dates)>=2:
        gaps = [b-a for a,b in zip(dates,dates[1:])]+[length+dates[0]-dates[-1]]
        if len(set(gaps))==1:
            periods.add(gaps[0])
    levels = list(phase_levels(length, attacks, periods))
    # Only observed complete grids with phase 0 or genuinely complete shifted
    # grids, or incomplete anchor 0, enter this compact profile.
    levels = [l for l in levels if l['phase_ticks']==0 or l['complete_grid']]
    readings = []
    for profile in row['accent_grid_profiles']:
        if profile['off_grid_note_ids']:
            continue
        for reading in profile['supported_groupings']:
            durations = [g*profile['grid_ticks'] for g in reading['groups']]
            readings.append({'groups':reading['groups'], 'basis':reading['basis'],
                             'cell_durations_ticks':durations,
                             'equal_group_durations':len(set(durations))==1,
                             'starts_ticks':[i*profile['grid_ticks'] for i in reading['group_starts']],
                             'note_ids':profile['note_ids']})
    return {'span_ticks':row['span_ticks'], 'signature':row['signature'],
            'source_layer':row['source_layer'], 'distinct_attack_dates':dates,
            'levels':levels, 'grouping_readings':readings}


def stable_surface_readings(before, after):
    """Relate adjacent profiles without selecting a preferred pulse level."""
    if (before['source_layer'] != after['source_layer'] or
            before['span_ticks'][1] != after['span_ticks'][0] or
            before['span_ticks'][1]-before['span_ticks'][0] != after['span_ticks'][1]-after['span_ticks'][0] or
            before['distinct_attack_dates'] != after['distinct_attack_dates']):
        return None

    def exact(profile):
        return {(l['period_ticks'],l['phase_ticks']) for l in profile['levels']
                if l['complete_grid'] and l['all_attacks_on_grid']}

    def tiers(profile):
        return {(l['period_ticks'],l['phase_ticks']) for l in profile['levels']
                if l['complete_grid'] and l['strict_velocity_tier']}

    def groups(profile):
        return {tuple(g['cell_durations_ticks']) for g in profile['grouping_readings']}

    stable = exact(before) & exact(after)
    if not stable:
        return None
    old_tiers,new_tiers = tiers(before),tiers(after)
    old_groups,new_groups = groups(before),groups(after)
    if (old_tiers==new_tiers and old_groups==new_groups and
            before['signature']==after['signature']):
        return None
    return {'kind':'stable_surface_pulse_readings',
            'span_ticks':[before['span_ticks'][0],after['span_ticks'][1]],
            'boundary_tick':after['span_ticks'][0],
            'source_layer':before['source_layer'],
            'stable_exact_levels':[list(x) for x in sorted(stable)],
            'before_tier_levels':[list(x) for x in sorted(old_tiers)],
            'after_tier_levels':[list(x) for x in sorted(new_tiers)],
            'before_group_durations':[list(x) for x in sorted(old_groups)],
            'after_group_durations':[list(x) for x in sorted(new_groups)],
            'before_signature':before['signature'], 'after_signature':after['signature'],
            'before':before, 'after':after}


def stable_surface_observations(profiles):
    previous = {}
    for profile in profiles:
        source = profile['source_layer']
        key = (source['track'],source['channel'],source['gm_percussion_key'])
        if key in previous:
            relation = stable_surface_readings(previous[key],profile)
            if relation:
                yield relation
        previous[key] = profile
