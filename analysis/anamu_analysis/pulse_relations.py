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
            "count_ratio": ratio, **layer_relation(first, second),
            "grid_evidence": pulse_grid_evidence(first, second, a, b, length)}



def pulse_grid_evidence(first, second, a, b, length):
    """Common grid is a geometric possibility, not independent perceived tactus."""
    unit = gcd(gcd(a["spacing_ticks"], b["spacing_ticks"]),
               abs(a["phase_ticks"]-b["phase_ticks"]))
    return {"common_grid_ticks": unit,
            "phase_repeat_ticks": lcm(a["spacing_ticks"], b["spacing_ticks"]),
            "distinct_observed_support": bool(set(first)-set(second)) and bool(set(second)-set(first)),
            "independent_tactus": "undetermined"}


def fit_reference_pulse(attacks, pulse, length):
    """Match actual dates to a prior complete pulse, without inventing attacks.

    Tolerance is explicitly one twelfth of the hypothesized spacing. Require
    distinct one-to-one matches and two observed dates; rests are not inferred.
    """
    dates = sorted(set(attacks))
    step, phase = pulse["spacing_ticks"], pulse["phase_ticks"]
    if len(dates) < 2 or any(not 0 <= t < length for t in dates):
        return None
    expected = list(range(phase, length, step))
    if len(expected) != pulse["count"]:
        return None
    matched = {}
    for t in dates:
        offsets = [(abs(t-e), e, t-e) for e in expected]
        distance, slot, residual = min(offsets)
        if distance*12 > step or slot in matched:
            return None
        matched[slot] = {"expected_tick": slot, "observed_tick": t, "residual_ticks": residual}
    rows = [matched[k] for k in sorted(matched)]
    residuals = [q["residual_ticks"] for q in rows]
    return {"reference_pulse": pulse, "matches": rows,
            "missing_positions": sorted(set(expected)-set(matched)),
            "tolerance_spacing_fraction": [1, 12],
            "residual_change_ticks": residuals[-1]-residuals[0],
            "monotone_residual_change": (residuals[-1] != residuals[0] and
                (all(x <= y for x, y in zip(residuals, residuals[1:])) or
                 all(x >= y for x, y in zip(residuals, residuals[1:]))))}


def contextual_cross_pulse(reference_first, reference_second, first, second, length):
    """Carry a prior non-nested ratio conditionally through partial/shifted dates."""
    ref = cross_pulse(reference_first, reference_second, length)
    if not ref:
        return None
    a, b = ref["first_pulse"], ref["second_pulse"]
    fit_a, fit_b = fit_reference_pulse(first, a, length), fit_reference_pulse(second, b, length)
    if not fit_a or not fit_b:
        return None
    partial = bool(fit_a["missing_positions"] or fit_b["missing_positions"])
    displaced = any(m["residual_ticks"] for fit in (fit_a, fit_b) for m in fit["matches"])
    if not (partial or displaced):
        return None
    return {"relation": "contextual_non_nested_pulse_candidate",
            "count_ratio": ref["count_ratio"], "first_pulse": a, "second_pulse": b,
            "first_fit": fit_a, "second_fit": fit_b,
            "partial_support": partial, "displaced_support": displaced,
            "ratio_basis": "prior_complete_cycle", **layer_relation(first, second),
            "grid_evidence": pulse_grid_evidence(first, second, a, b, length)}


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
