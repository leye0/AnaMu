"""Conditional metric hierarchy and displacement on an explicit eighth grid."""
from .rhythmic_relations import groupings, group_starts, accent_relations


def metric_hierarchy(signature, slots, unit, origin, notes=(), percussion=False):
    """Compare conventional and alternative groupings; never infer a heard beat.

    Slots contain encoded velocities, notes contain literal key intervals.
    A held weak attack over an unarticulated stronger point is a conditional
    syncopation candidate, not a tie, accent, or harmonic suspension finding.
    """
    n, d = signature
    count = len(slots)
    if d not in (4, 8) or not 2 <= count <= 12:
        return []
    conventional = ((2,) * n if d == 4 else
                    (3,) * (n // 3) if n >= 6 and n % 3 == 0 else
                    (2,) * (n // 2) if n in (2, 4) else None)
    candidates = list(groupings(count))
    if conventional is not None and conventional not in candidates:
        candidates.insert(0, conventional)
    occupied = {i for i, velocities in enumerate(slots) if velocities}
    support = {tuple(c['groups']): c['basis'] for c in accent_relations(slots)}
    # The same strict relation also applies to simple short bars (2 or 4 eighths).
    result = []
    for groups in candidates:
        starts = set(group_starts(groups))
        levels = [2 if i == 0 else 1 if i in starts else 0 for i in range(count)]
        if groups == (2, 2, 2, 2):
            levels[0], levels[4] = 3, 2
        basis = support.get(groups)
        if occupied == starts:
            basis = 'attack_positions'
        elif occupied == set(range(count)):
            strong = [v for i in starts for v in slots[i]]
            weak = [v for i in occupied - starts for v in slots[i]]
            if weak and min(strong) > max(weak):
                basis = 'separated_velocity_tiers'
        held = []
        if not percussion:
            for note in notes:
                delta = note['onset_tick'] - origin
                end = note.get('release_tick')
                if end is None or delta < 0 or delta % unit or delta >= count * unit:
                    continue
                slot = delta // unit
                crossed = [i for i in range(slot + 1, count)
                           if levels[i] > levels[slot] and i not in occupied
                           and origin + i * unit < end]
                if crossed:
                    held.append({'note_id': note['id'], 'onset_tick': note['onset_tick'],
                                 'release_tick': end, 'stronger_unattacked_slots': crossed})
        result.append({'groups': list(groups), 'conventional_for_signature': groups == conventional,
                       'accent_support': basis, 'slot_strengths': levels,
                       'group_start_attacks': sorted(starts & occupied),
                       'unattacked_group_starts': sorted(starts - occupied),
                       'between_group_attacks': sorted(occupied - starts),
                       'held_displacement_candidates': held})
    return result
