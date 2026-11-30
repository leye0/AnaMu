"""Relations between explicit pulse sequences and cyclic boundaries."""
from math import gcd, lcm
from .rhythmic_relations import layer_relation


def circular_pulse(attacks, length):
    """A uniform circular profile in a supplied cycle, with its actual phase."""
    positions = sorted(set(attacks))
    if len(positions) < 2 or positions[0] < 0 or positions[-1] >= length:
        return None
    gaps = [b-a for a, b in zip(positions, positions[1:])] + [length+positions[0]-positions[-1]]
    if len(set(gaps)) != 1:
        return None
    return {"count": len(positions), "spacing_ticks": gaps[0], "phase_ticks": positions[0]}


def cross_pulse(first, second, length):
    a, b = circular_pulse(first, length), circular_pulse(second, length)
    if not a or not b:
        return None
    divisor = gcd(a["count"], b["count"])
    ratio = [a["count"]//divisor, b["count"]//divisor]
    if min(ratio) < 2:
        return None  # Nested or equal pulses, not this non-nested relation.
    return {"relation": "non_nested_pulse_candidate", "first_pulse": a, "second_pulse": b,
            "count_ratio": ratio, **layer_relation(first, second)}


def union_reduction(reference_first, reference_second, first, second):
    """Detect a change that keeps the union but removes coincident occurrences."""
    ra, rb, a, b = map(set, (reference_first, reference_second, first, second))
    if not (a <= ra and b <= rb and (a | b) == (ra | rb)):
        return None
    removed_a, removed_b = ra-a, rb-b
    if not (removed_a or removed_b) or not (removed_a | removed_b) <= (ra & rb):
        return None
    return {"relation": "union_preserving_reduction_candidate", "removed_first": sorted(removed_a),
            "removed_second": sorted(removed_b), **layer_relation(first, second)}


def regular_runs(attacks):
    """Maximal runs of at least two equal successive inter-onset intervals."""
    dates = sorted(set(attacks))
    i = 0
    while i+2 < len(dates):
        period = dates[i+1]-dates[i]
        j = i+1
        while j+1 < len(dates) and dates[j+1]-dates[j] == period:
            j += 1
        if j-i >= 2:
            yield dates[i:j+1], period
        i = j


def cross_boundary_cycle(attacks, period, anchor, bar_length):
    divisor = gcd(period, bar_length)
    ratio = [bar_length//divisor, period//divisor]
    if min(ratio) < 2:
        return None
    boundaries = [t for t in attacks if (t-anchor)%bar_length == 0]
    return {"relation": "cross_boundary_cycle_candidate", "bar_to_pulse_period_ratio": ratio,
            "pulse_period_ticks": period, "bar_length_ticks": bar_length,
            "phase_repeat_ticks": lcm(period, bar_length), "observed_boundary_coincidences": boundaries,
            "pulse_attacks": attacks, "meter_anchor_tick": anchor}
