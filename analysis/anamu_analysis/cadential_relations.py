"""Conditional cadence shapes and literal articulation evidence.

Pitch extrema are not identified musical voices. The function does not infer
phrase boundaries, key, meter, or acoustic sustain.
"""
from __future__ import annotations

from .tonal_relations import collection, dominant_roots


def _release_only(left, right):
    return (left['span'][1] == right['span'][0]
            and set(right['ids']) < set(left['ids']))


def _arrival_modes(keys, root):
    pcs = {p % 12 for p in keys}
    return [mode for mode, third in (('major', 4), ('minor', 3))
            if collection(root, (0, third)) <= pcs <= collection(root, (0, third, 7))]


def _boundary(frames, i):
    j = i
    while j + 1 < len(frames) and _release_only(frames[j], frames[j + 1]):
        j += 1
    end = frames[j]['span'][1]
    return j, {'arrival_key_activity_end_tick': end,
               'silence_before_next_pitched_activity_ticks': (
                   frames[j + 1]['span'][0] - end if j + 1 < len(frames) else None),
               'no_later_pitched_activity': j + 1 == len(frames)}


def cadential_arrivals(frames):
    """Compare observed V–I and V–vi shapes, allowing literal release tails.

    A gap no longer than either anchor duration is a search constraint only.
    A release tail may be crossed only by strict note-ID subset inclusion.
    No sound is imputed to any silence, and no cadence verdict follows.
    """
    for i in range(1, len(frames)):
        after = frames[i]
        j = i - 1
        while j > 0 and _release_only(frames[j - 1], frames[j]):
            j -= 1
        before = frames[j]
        gap = after['span'][0] - frames[i - 1]['span'][1]
        if gap > min(before['span'][1]-before['span'][0], after['span'][1]-after['span'][0]):
            continue
        for root, quality in dominant_roots(before['keys']):
            target = (root+5) % 12
            modes = _arrival_modes(after['keys'], target)
            vi = (target+9) % 12
            deceptive = (min(after['keys']) % 12 == vi and
                         {k % 12 for k in after['keys']} in
                         (collection(vi,(0,3,7)), collection(vi,(0,3,7,10))))
            top_step = max(after['keys'])-max(before['keys'])
            if quality == 'triad' and not (top_step == 1 and max(before['keys']) % 12 == (target-1)%12):
                continue
            if not (modes or deceptive):
                continue
            root_v = min(before['keys']) % 12 == root
            root_i = min(after['keys']) % 12 == target
            top_i = max(after['keys']) % 12 == target
            shape = ('perfect_authentic_criteria_compatible' if modes and root_v and root_i and top_i
                     else 'imperfect_authentic_criteria_compatible' if modes
                     else 'major_key_deceptive_motion_compatible')
            end, boundary = _boundary(frames, i)
            yield {'relation': shape, 'anchor_index': j, 'arrival_index': i,
                   'evidence_indices': list(range(j, min(end+2,len(frames)))),
                   'dominant_root_pc': root, 'candidate_tonic_pc': target,
                   'dominant_quality': quality, 'tonic_modes': modes,
                   'dominant_root_position': root_v, 'arrival_tonic_in_bass': root_i,
                   'arrival_tonic_in_highest_key': top_i, 'highest_key_motion_semitones': top_step,
                   'lowest_key_motion_semitones': min(after['keys'])-min(before['keys']),
                   'release_tail_ticks': frames[i-1]['span'][1]-before['span'][1],
                   'intersonority_silence_ticks': gap, **boundary,
                   'phrase_closure': 'not_established'}
