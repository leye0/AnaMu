"""Chromatic harmonic relations independent of input media and creative search."""
from __future__ import annotations

from .tonal_relations import collection, dominant_relation, dominant_roots


def pcs(frame):
    return {key % 12 for key in frame['keys']}


def directed_lines(before, after, pc, delta):
    a, b = before.get('lines'), after.get('lines')
    if a is None or b is None:
        return None
    return sorted(line for line, pitch in a.items()
                  if pitch % 12 == pc and line in b and b[line]-pitch == delta)


def exact_neighbor_motif(previous, current, following):
    """Exact line-return motif shared by every exact collection family.

    Requires the same source lines in all three frames, an exact return of
    the preceding registered pitches after the middle frame, at least one
    line held at pitch and at least one line moving by at most two
    semitones into the middle frame and back. The middle pitch collection
    must differ from the outer collection, so a repeated collection alone
    is not a neighbor motif. This is line geometry only: it names no
    ornamental function and no diminished/augmented/German identity.
    """
    if not (previous and current and following):
        return None
    a, b, c = (f.get('lines') for f in (previous, current, following))
    if not a or not b or not c or a.keys() != b.keys() or b.keys() != c.keys():
        return None
    if a != c or pcs(previous) != pcs(following) or pcs(previous) == pcs(current):
        return None
    held = sorted(line for line in a if a[line] == b[line])
    neighbors = sorted(line for line in a if 0 < abs(b[line]-a[line]) <= 2)
    if not held or not neighbors or len(held) + len(neighbors) != len(a):
        return None
    return {'relation': 'common_tone_exact_neighbor_motif',
            'stable_lines': held, 'neighbor_lines': neighbors,
            'support': 'exact_return_of_lines'}


def triad_modes(frame, root):
    return [mode for mode, third in (('major', 4), ('minor', 3))
            if collection(root, (0, third, 7)) == pcs(frame)]


def diminished_relations(previous, current, following):
    """Retain every possible leading-tone reading, with distinct evidence."""
    pitches = pcs(current)
    roots = sorted(r for r in pitches if pitches == collection(r, (0, 3, 6, 9)))
    if not roots:
        return []
    result = []
    for root in roots:
        target = (root+1)%12
        modes = triad_modes(following, target) if following else []
        rising = directed_lines(current, following, root, 1) if following else None
        result.append({'relation': 'diminished_leading_tone_reading',
                       'leading_tone_pc': root, 'target_pc': target,
                       'arrival_modes': modes, 'leading_tone_up_lines': rising,
                       'support': ('target_and_tendency' if modes and rising else
                                   'target_collection_only' if modes else 'target_not_observed')})
    motif = exact_neighbor_motif(previous, current, following)
    if motif:
        result.append(dict(motif, relation='common_tone_diminished_neighbor_candidate'))
    elif previous and following and any(f.get('lines') is None for f in (previous, current, following)):
        # No line correspondence is available (duplicate track/channel in
        # MIDI, non-singleton line in a score): only the outer collections
        # can be compared. Never pair pitches into invented voices; the
        # candidate stays at collection level, distinct from the exact
        # line return above. Contiguity is preserved when spans are known.
        spans = [f.get('span') for f in (previous, current, following)]
        contiguous = (any(s is None for s in spans)
                      or (spans[0][1] == spans[1][0] and spans[1][1] == spans[2][0]))
        def registered_multiset(frame):
            multiset = frame.get('registered_multiset')
            return sorted(multiset) if multiset is not None else sorted(frame['keys'])
        outer = pcs(previous)
        if contiguous and outer and outer == pcs(following) and outer != pitches:
            result.append({'relation': 'diminished_neighbor_collection_candidate',
                           'evidence_level': 'collection_level',
                           'support': 'collection_level_return',
                           'outer_pitch_classes': sorted(outer),
                           'inner_pitch_classes': sorted(pitches),
                           'common_pitch_classes_all_three': sorted(outer & pitches),
                           'outer_registered_multiset_equal': (
                               registered_multiset(previous) == registered_multiset(following)),
                            'line_correspondence': 'unavailable_line'})
    return result


def augmented_sixth_relations(current, following, later=None, reference_pc=None):
    """Compare German-sixth and dominant-seventh directions on the same keys.

    A pitch-class equivalence is not a notated augmented sixth. Only report
    a Ger+6 comparison when converging lines or the provisional center
    make the hypothesis relevant.
    """
    if not following:
        return []
    result = []
    for root, quality in dominant_roots(current['keys']):
        if quality != 'seventh' or pcs(current) != collection(root, (0,4,7,10)):
            continue
        goal = (root-1)%12
        down = directed_lines(current, following, root, -1)
        up = directed_lines(current, following, (root+10)%12, 1)
        converges = bool(down and up and min(following['keys'])%12 == goal)
        if not converges and reference_pc != (goal+5)%12:
            continue
        # The octave goal may support a cadential 6/4 or a direct dominant.
        following_pcs = pcs(following)
        six_four = following_pcs in (collection(goal,(0,5,8)), collection(goal,(0,5,9)))
        direct = following_pcs == collection(goal,(0,4,7)) or following_pcs == collection(goal,(0,4,7,10))
        confirmed = bool(later and any(r == goal for r, _ in dominant_roots(later['keys'])))
        result.append({'relation':'german_sixth_preparation_candidate', 'enharmonic_dominant_root_pc':root,
                       'dominant_goal_pc':goal, 'reference_tonic_pc':(goal+5)%12,
                       'lowered_sixth_down_lines':down, 'raised_fourth_up_lines':up,
                       'following_six_four_compatible':six_four,'following_dominant_compatible':direct,
                       'later_dominant_compatible':confirmed,
                       'support': ('converging_lines_and_goal' if converges else
                                   'convergence_not_established')})
        for alternative in dominant_relation(current, following):
            if alternative['dominant_root_pc'] == root:
                result.append(dict(alternative, relation='enharmonic_dominant_seventh_reading',
                                   support=('target_collection_observed' if alternative['arrival_modes']
                                            else 'target_not_observed')))
    return result
