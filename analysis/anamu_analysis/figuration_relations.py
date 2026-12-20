"""Compare attack realizations on an explicitly chosen anchor grid."""
from collections import Counter, defaultdict


def partition_profile(profile, unit):
    """Separate exact anchor attacks from interstitial attacks, keeping multiplicity."""
    return (tuple((tick, keys) for tick, keys in profile if tick%unit == 0),
            tuple((tick, keys) for tick, keys in profile if tick%unit != 0))


def attack_multiset(profile):
    return Counter((tick, key) for tick, keys in profile for key in keys)


def interstitial_difference(first, second):
    """Return direction of a strict multiset inclusion, or equality/incomparability."""
    a, b = attack_multiset(first), attack_multiset(second)
    if a == b:
        return 0
    if a <= b:
        return 1
    if b <= a:
        return -1
    return None


def figuration_relations(profiles, unit, min_spans=2):
    """Find non-overlapping repeated anchor profiles with added interstitial attacks.

    The grid and minimum span length are search parameters, not a reduction
    of musical structure. Added attacks are not necessarily ornaments.
    """
    if unit <= 0 or min_spans < 1:
        raise ValueError('positive grid unit and minimum span required')
    bars = [partition_profile(p, unit) for p in profiles]
    index = defaultdict(list)
    for i,(anchors,_) in enumerate(bars):
        if anchors:
            index[anchors].append(i)
    covered_until = {}
    for i,(anchors,_) in enumerate(bars):
        if not anchors:
            continue
        for j in index[anchors]:
            distance = j-i
            if distance < min_spans or i < covered_until.get(distance,0):
                continue
            length = direction = 0
            differences = []
            while i+length<j and j+length<len(bars):
                a,b = bars[i+length], bars[j+length]
                if not a[0] or a[0] != b[0]:
                    break
                delta = interstitial_difference(a[1],b[1])
                if delta is None or (direction and delta and direction != delta):
                    break
                direction = direction or delta
                ac,bc = attack_multiset(a[1]),attack_multiset(b[1])
                differences.append({'span_offset':length,
                                    'added_in_second':sorted((tick,key,n) for (tick,key),n in (bc-ac).items()),
                                    'added_in_first':sorted((tick,key,n) for (tick,key),n in (ac-bc).items())})
                length += 1
            if length < min_spans or not direction:
                continue
            covered_until[distance] = i+length
            yield {'relation':'anchor_preserving_interstitial_addition_candidate',
                   'first_span_index':i,'second_span_index':j,'matched_spans':length,
                   'denser_occurrence':'second' if direction==1 else 'first',
                   'differences':differences,'grid_unit_ticks':unit}
