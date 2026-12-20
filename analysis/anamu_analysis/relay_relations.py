"""Reciprocal exchange of two explicitly represented musical realizations."""
from collections import defaultdict
from itertools import combinations


def exchange_relations(bars, min_spans=2):
    """Find maximal non-overlapping spans with two distinct profiles exchanged.

    A bar is a mapping of source-layer identities to exact attack profiles.
    Matching is not a claim of thematic priority or instrument identity.
    """
    if min_spans < 1:
        raise ValueError('min_spans must be positive')
    layers = sorted({layer for bar in bars for layer in bar})
    for a, b in combinations(layers, 2):
        pairs = [(bar.get(a, ()), bar.get(b, ())) for bar in bars]
        index = defaultdict(list)
        for i, pair in enumerate(pairs):
            if pair[0] and pair[1] and pair[0] != pair[1]:
                index[pair].append(i)
        covered_until = {}
        for i, (x, y) in enumerate(pairs):
            if not x or not y or x == y:
                continue
            for j in index.get((y, x), ()):
                if j <= i:
                    continue
                distance = j-i
                if i < covered_until.get(distance, 0):
                    continue
                length = 0
                while i+length < j and j+length < len(bars):
                    left, right = pairs[i+length], pairs[j+length]
                    if left != right[::-1] or not (left[0] or left[1]):
                        break
                    length += 1
                if length < min_spans:
                    continue
                covered_until[distance] = i+length
                unchanged = [layer for layer in layers if layer not in (a,b)
                             and any(bars[i+k].get(layer) for k in range(length))
                             and all(bars[i+k].get(layer, ()) == bars[j+k].get(layer, ())
                                     for k in range(length))]
                yield {'relation': 'reciprocal_source_profile_exchange_candidate',
                       'first_span_index': i, 'second_span_index': j,
                       'matched_spans': length, 'exchanged_layers': [a,b],
                       'unchanged_active_layers': unchanged}
