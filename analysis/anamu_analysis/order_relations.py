"""Order and uniform transposition of explicitly selected attack profiles."""
from collections import defaultdict
from itertools import combinations


def normalized_profile(profile):
    """Normalize pitch only; retain positions, source partitions and multiplicity."""
    if not profile:
        return None
    origin = min(row[3] for row in profile)
    return tuple(sorted((tick, track, channel, key-origin)
                        for tick, track, channel, key in profile)), origin


def active_runs(profiles):
    """Contiguous nonempty attack spans, not inferred sections."""
    start = None
    for i, profile in enumerate(profiles):
        if profile and start is None:
            start = i
        elif not profile and start is not None:
            yield start, i
            start = None
    if start is not None:
        yield start, len(profiles)


def compare_order(first, second):
    """A full, uniquely determined bijection of spans under local transposition.

    Duplicated normalized profiles are deliberately unresolved; do not choose
    among equivalent assignments using their order. This would hide permutations.
    """
    if len(first) != len(second) or len(first) < 2:
        return None
    a = [normalized_profile(p) for p in first]
    b = [normalized_profile(p) for p in second]
    if any(p is None for p in a+b):
        return None
    lookup = defaultdict(list)
    for j, (sig, _) in enumerate(b):
        lookup[sig].append(j)
    if len({sig for sig, _ in a}) != len(a) or any(len(v) != 1 for v in lookup.values()):
        return None
    if any(sig not in lookup for sig, _ in a):
        return None
    mapping = [lookup[sig][0] for sig, _ in a]
    shifts = [b[j][1]-a[i][1] for i,j in enumerate(mapping)]
    blocks = []
    for i, (j, shift) in enumerate(zip(mapping, shifts)):
        if blocks and blocks[-1]['response_end'] == j and blocks[-1]['shift_semitones'] == shift:
            blocks[-1]['reference_end'] = i+1
            blocks[-1]['response_end'] = j+1
        else:
            blocks.append({'reference_start':i, 'reference_end':i+1,
                           'response_start':j, 'response_end':j+1,
                           'shift_semitones':shift})
    order = sorted(range(len(blocks)), key=lambda i: blocks[i]['response_start'])
    return {'relation':'reordered_attack_blocks_candidate' if mapping != sorted(mapping)
            else 'same_order_attack_blocks_candidate',
            'reference_to_response_span_indices':mapping, 'blocks':blocks,
            'response_block_order':order}


def order_relations(profiles):
    """Compare complete attack runs separated by one or more empty spans."""
    for (i,k),(j,l) in combinations(active_runs(profiles),2):
        relation = compare_order(profiles[i:k], profiles[j:l])
        if relation is not None:
            yield dict(relation, reference_span_indices=[i,k], response_span_indices=[j,l])
