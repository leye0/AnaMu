"""Exact timing and encoded accent relations, independent of MIDI and perception."""
from fractions import Fraction
from functools import lru_cache
from itertools import combinations


def groupings(length):
    """Ordered partitions into binary and ternary cells, not an exhaustive meter theory."""
    if length == 0:
        yield ()
    for size in (2, 3):
        if length >= size:
            for tail in groupings(length-size):
                yield (size,)+tail


def group_starts(groups):
    return tuple(sum(groups[:i]) for i in range(len(groups)))


def accent_relations(slots):
    """Compare exact onset support and strictly separated velocity tiers."""
    count = len(slots)
    if not 5 <= count <= 12:
        return []
    occupied = {i for i, values in enumerate(slots) if values}
    result = []
    for groups in groupings(count):
        starts = set(group_starts(groups))
        if occupied == starts:
            result.append({"groups": list(groups), "basis": "attack_positions"})
        elif len(occupied) == count:
            # Use every command in each group, not a maximum from a chord.
            strong = [v for i in starts for v in slots[i]]
            weak = [v for i in range(count) if i not in starts for v in slots[i]]
            if weak and min(strong) > max(weak):
                result.append({"groups": list(groups), "basis": "separated_velocity_tiers",
                               "group_start_min": min(strong), "other_max": max(weak)})
    return result


@lru_cache(maxsize=8192, typed=True)
def _nearest_relative(delta, unit):
    """Immutable, bounded cache of exact geometry, with no event identity."""
    pos = Fraction(delta, unit)
    lo = pos.numerator//pos.denominator
    offsets = [(i, Fraction(delta)-i*unit) for i in (lo, lo+1)]
    best = min(abs(delta) for _, delta in offsets)
    return tuple((i, delta) for i, delta in offsets if abs(delta)==best)


def nearest_grid(tick, origin, unit):
    """Signed residuals from an explicitly supplied grid; keep equidistant choices.

    Return a fresh list: cached immutable pairs never expose mutable state.
    Numeric argument types remain distinct in the cache.
    """
    return list(_nearest_relative(tick-origin, unit))


def layer_relation(first, second):
    """Attack coincidence/coverage of two explicitly selected rhythmic layers."""
    a, b = set(first), set(second)
    return {"first_attacks": sorted(a), "second_attacks": sorted(b),
            "coincidences": sorted(a & b), "first_only": sorted(a-b),
            "second_only": sorted(b-a), "union": sorted(a | b)}
