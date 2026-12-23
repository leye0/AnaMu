"""Pitch-class relations in 12-tone equal temperament, independent of input.

A set is unordered; a row is ordered. Neither establishes musical function.
"""
from functools import lru_cache
from itertools import combinations


def pitch_classes(keys):
    return tuple(sorted({key % 12 for key in keys}))


def transform(values, sign, offset, retrograde=False):
    """Apply T_n (sign=1) or I_n (sign=-1); optionally reverse ordered values."""
    if sign not in (-1, 1):
        raise ValueError('Pitch-class affine sign must be +1 or -1')
    result = tuple((sign * value + offset) % 12 for value in values)
    return result[::-1] if retrograde else result


def set_transformations(source, target):
    source, target = pitch_classes(source), pitch_classes(target)
    return [{'sign': sign, 'offset': n} for sign,n in _set_transformations(source,target)]


@lru_cache(maxsize=4096)
def _set_transformations(source, target):
    if not source or len(source) != len(target):
        return ()
    return tuple((sign,n) for sign in (1, -1) for n in range(12)
                 if pitch_classes(transform(source, sign, n)) == target)


def normal_order(values):
    """Circular ordering of minimum span; ties packed toward the left.

    Compare distances from the first to the last, penultimate, etc. This
    declares the convention rather than assuming a particular Forte catalogue.
    """
    values = pitch_classes(values)
    if not values:
        return ()
    rotations = [values[i:] + tuple(x+12 for x in values[:i]) for i in range(len(values))]
    return min(rotations, key=lambda r: (tuple(x-r[0] for x in r[:0:-1]), r[0]))


def prime_form(values):
    """T/I-normalized representative using the same left-packed convention."""
    values = pitch_classes(values)
    if not values:
        return ()
    options = [normal_order(values), normal_order(transform(values, -1, 0))]
    normalized = [tuple(x-r[0] for x in r) for r in options]
    return min(normalized, key=lambda r: tuple(reversed(r)))


def interval_vector(values):
    counts = [0]*6
    for a, b in combinations(pitch_classes(values), 2):
        distance = b-a
        counts[min(distance, 12-distance)-1] += 1
    return tuple(counts)


@lru_cache(maxsize=4096)
def _description(pcs):
    return {'pitch_classes': pcs, 'cardinality': len(pcs),
            'normal_order_unwrapped': normal_order(pcs), 'prime_form': prime_form(pcs),
            'interval_class_vector': interval_vector(pcs),
            'self_transformations': set_transformations(pcs, pcs)}


def describe_collection(keys):
    return _description(pitch_classes(keys))


def collection_relation(source, target):
    a, b = pitch_classes(source), pitch_classes(target)
    shared = sorted(set(a) & set(b))
    operations = set_transformations(a, b)
    return {'source': describe_collection(a), 'target': describe_collection(b),
            'transformations': operations, 'common_pitch_classes': shared,
            'removed_pitch_classes': sorted(set(a)-set(b)), 'added_pitch_classes': sorted(set(b)-set(a)),
            'z_related': len(a)==len(b) and len(a)>=4 and not operations and interval_vector(a)==interval_vector(b)}


def ordered_class(values):
    """Canonical ordered T/I/R/RI orbit key, without sorting attacks."""
    values = tuple(values)
    if not values:
        return ()
    return min(transform(values, sign, -sign*(values[-1] if reverse else values[0]), reverse)
               for reverse in (False, True) for sign in (1, -1))


def ordered_relation(source, target, allow_retrograde=True):
    """Exact ordered T/I/R/RI and residual evidence, with no edit tolerance."""
    a, b = tuple(p % 12 for p in source), tuple(p % 12 for p in target)
    if not a or len(a)!=len(b):
        return None
    operations = []
    direct_offsets = [(y-x)%12 for x,y in zip(a,b)]
    inversion_offsets = [(y+x)%12 for x,y in zip(a,b)]
    for reverse in (False, True) if allow_retrograde else (False,):
        first = a[-1] if reverse else a[0]
        for sign in (1, -1):
            n = (b[0]-sign*first)%12
            if transform(a, sign, n, reverse)==b:
                operations.append({'sign': sign, 'offset': n, 'retrograde': reverse})
    return {'source_order': a, 'target_order': b, 'operations': operations,
            'direct_offsets_by_rank': direct_offsets, 'inversion_offsets_by_rank': inversion_offsets,
            'same_pitch_class_set': pitch_classes(a)==pitch_classes(b),
            'source_is_twelve_distinct_attacks': len(a)==len(set(a))==12,
            'target_is_twelve_distinct_attacks': len(b)==len(set(b))==12}


SCALE_TEMPLATES = {'whole_tone': (0,2,4,6,8,10), 'major_pentatonic': (0,2,4,7,9),
                   'octatonic': (0,1,3,4,6,7,9,10)}


def collection_memberships(keys, minimum_cardinality=5):
    """Exact/subset compatibility, with every distinct transposed collection."""
    pcs = frozenset(pitch_classes(keys))
    if len(pcs)<minimum_cardinality:
        return []
    result = []
    for family, template in SCALE_TEMPLATES.items():
        seen = set()
        for n in range(12):
            candidate = frozenset(transform(template, 1, n))
            if candidate in seen or not pcs<=candidate:
                continue
            seen.add(candidate)
            result.append({'family': family, 'collection': sorted(candidate), 'complete': pcs==candidate,
                           'missing_pitch_classes': sorted(candidate-pcs)})
    return result
