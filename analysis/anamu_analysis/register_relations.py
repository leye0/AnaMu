"""Reciprocal octave shifts of selected low and high attack anchors."""
from collections import defaultdict
from .melodic_relations import (interval_signature, affine_parameters, matches_note,
                                compare_realizations, occurrence)


def anchor_exchange_relations(anchors, min_anchors=4):
    """Compare two non-overlapping passages of explicitly selected anchor pairs.

    Missing pairs interrupt the search. An anchor is not an inferred voice.
    """
    if min_anchors < 3:
        raise ValueError('min_anchors must be at least three')
    index = defaultdict(list)
    signatures = {}
    for i in range(len(anchors)-min_anchors+1):
        window = anchors[i:i+min_anchors]
        if any(pair is None for pair in window):
            continue
        low, high = map(list, zip(*window))
        sig = interval_signature(low), interval_signature(high)
        if all(sig):
            index[sig].append(i)
            signatures[i] = sig
    covered_until = {}
    for i, sig in signatures.items():
        for j in index.get(sig[::-1], ()):
            distance = j-i
            if distance < min_anchors or i < covered_until.get(distance, 0):
                continue
            first_low, first_high = map(list, zip(*anchors[i:i+min_anchors]))
            second_low, second_high = map(list, zip(*anchors[j:j+min_anchors]))
            up = affine_parameters(first_low,second_high,1)
            down = affine_parameters(first_high,second_low,1)
            if not (up[1]>0 and down[1]<0 and up[1]%12==down[1]%12==0
                    and up[2]==down[2]==1 and up[3]==down[3]):
                continue
            length = min_anchors
            while i+length<j and j+length<len(anchors):
                a,b = anchors[i+length],anchors[j+length]
                if a is None or b is None or not (matches_note(a[0],b[1],up) and matches_note(a[1],b[0],down)):
                    break
                length += 1
            first_low, first_high = map(list, zip(*anchors[i:i+length]))
            second_low, second_high = map(list, zip(*anchors[j:j+length]))
            upward = compare_realizations(first_low,second_high,1)
            downward = compare_realizations(first_high,second_low,1)
            if upward is None or downward is None:
                continue
            covered_until[distance] = i+length
            yield {'relation':'reciprocal_octave_anchor_exchange_candidate',
                   'first_span_index':i,'second_span_index':j,'matched_anchors':length,
                   'low_to_high':dict(upward, source=occurrence('low_anchor',first_low),
                                      response=occurrence('high_anchor',second_high)),
                   'high_to_low':dict(downward, source=occurrence('high_anchor',first_high),
                                      response=occurrence('low_anchor',second_low))}
