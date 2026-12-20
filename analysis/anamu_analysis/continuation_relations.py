"""Exact multi-layer attack prefixes and their divergent continuations."""
from bisect import bisect_left
from collections import defaultdict
from itertools import zip_longest


def compare_prefix(groups, starts, a, b, end):
    """Compare two selected entries without crossing the next selected entry.

    Groups contain absolute tick, immutable attack signature, and evidence IDs.
    A truncated comparison is distinguished from a witnessed divergence.
    """
    ia, ib = bisect_left(starts, a), bisect_left(starts, b)
    horizon = min(b-a, end-b)
    left_end, right_end = bisect_left(starts, a+horizon), bisect_left(starts, b+horizon)
    count = attacks = 0
    for left, right in zip_longest(groups[ia:left_end], groups[ib:right_end]):
        ra = left[0]-a if left else None
        rb = right[0]-b if right else None
        if not left or not right or (ra, left[1]) != (rb, right[1]):
            return {'matched_attack_groups':count, 'matched_attacks':attacks,
                    'matched_reference_ids':[uid for g in groups[ia:ia+count] for uid in g[2]],
                    'matched_return_ids':[uid for g in groups[ib:ib+count] for uid in g[2]],
                    'comparison_horizon_ticks':horizon, 'first_difference':{
                        'reference_relative_tick':ra, 'return_relative_tick':rb,
                        'reference_signature':left[1] if left else None,
                        'return_signature':right[1] if right else None,
                        'reference_note_ids':left[2] if left else [],
                        'return_note_ids':right[2] if right else []}}
        count += 1
        attacks += len(left[1])
    return {'matched_attack_groups':count, 'matched_attacks':attacks,
            'matched_reference_ids':[uid for g in groups[ia:ia+count] for uid in g[2]],
            'matched_return_ids':[uid for g in groups[ib:ib+count] for uid in g[2]],
            'comparison_horizon_ticks':horizon, 'first_difference':None}


def continuation_candidates(groups, anchors, end, seed_groups=3):
    """Compare recurring measure-aligned incipits to their earliest occurrence.

    The seed is a search scope, not a definition of thematic identity. Require
    at least two returns and a witnessed shorter continuation before reporting
    a contrast. No interpretation of phrase or recapitulation is implied.
    """
    if seed_groups < 2:
        raise ValueError('seed_groups must be at least two')
    dates = [g[0] for g in groups]
    index = defaultdict(list)
    for anchor in anchors:
        i = bisect_left(dates, anchor)
        seed = groups[i:i+seed_groups]
        if len(seed) != seed_groups or seed[0][0] != anchor or seed[-1][0] >= end:
            continue
        if len({g[1] for g in seed}) < 2:
            continue
        index[tuple((g[0]-anchor, g[1]) for g in seed)].append(anchor)
    for entries in index.values():
        if len(entries) < 3:
            continue
        reference = entries[0]
        comparisons = []
        for j, entry in enumerate(entries[1:], 1):
            # Prevent one candidate from extending through another occurrence.
            boundary = entries[j+1] if j+1 < len(entries) else end
            limit = min(boundary, entry+entries[1]-reference)
            c = compare_prefix(groups, dates, reference, entry, limit)
            if c['matched_attack_groups'] >= seed_groups:
                comparisons.append(dict(c, return_tick=entry))
        if not any(a['first_difference'] and a['matched_attack_groups'] < b['matched_attack_groups']
                   for a in comparisons for b in comparisons):
            continue
        yield {'relation':'contrasting_continuations_after_shared_incipit',
               'reference_tick':reference, 'seed_attack_groups':seed_groups,
               'comparisons':comparisons, 'formal_function':'not_established'}
