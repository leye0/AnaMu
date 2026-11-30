"""Reusable interval and voice-leading relations for explicit pitched lines.

No MIDI semantics, key inference, search strategy or stylistic verdict here.
"""
from __future__ import annotations


def motion(before, after):
    """Signed movement for each explicitly corresponding line."""
    return {line: after[line] - pitch for line, pitch in before.items()
            if line in after}


def bass_intervals(lines, bass):
    """Chromatic intervals reduced to pitch classes above the bass."""
    return {line: (pitch - lines[bass]) % 12 for line, pitch in lines.items()}


def step(delta):
    return abs(delta) in (1, 2)


def pitch_classes(lines):
    return {pitch % 12 for pitch in lines.values()}


def six_four_relations(previous, current, following, bass, continuation=None):
    """Evaluate local common-practice 6/4 patterns on aligned pitched lines.

    The caller provides line correspondence and bass; these are not inferred
    here. A candidate is a compatibility relation, not a functional verdict.
    """
    if not current or bass not in current:
        return []
    intervals = bass_intervals(current, bass)
    if set(intervals.values()) not in ({0, 5, 8}, {0, 5, 9}):
        return []
    if following is None or current.keys() != following.keys():
        return []
    if min(current.values()) != current[bass] or min(following.values()) != following[bass]:
        return []
    after = bass_intervals(following, bass)
    moves = motion(current, following)
    candidates = []
    fourth = [line for line in intervals if intervals[line] == 5
              and after[line] in (3, 4) and moves[line] == after[line] - 5]
    sixth = [line for line in intervals if intervals[line] in (8, 9)
             and after[line] == 7 and moves[line] == 7 - intervals[line]]
    if moves[bass] == 0 and fourth and sixth and set(after.values()) in ({0, 3, 7}, {0, 4, 7}, {0, 4, 7, 10}):
        item = {"relation": "cadential_six_four_candidate",
                "fourth_to_third_lines": fourth, "sixth_to_fifth_lines": sixth,
                "explanation": "Basse stable, quarte et sixte descendantes vers tierce et quinte: préparation possible de dominante."}
        if continuation is not None and continuation.keys() == current.keys():
            target = (current[bass] + 5) % 12
            item["following_root_position_tonic_compatible"] = (
                min(continuation.values()) % 12 == target and
                pitch_classes(continuation) in ({target, (target+3)%12, (target+7)%12},
                                                {target, (target+4)%12, (target+7)%12}))
        candidates.append(item)
    if previous is None or previous.keys() != current.keys() or min(previous.values()) != previous[bass]:
        return candidates
    before = motion(previous, current)
    if (step(before[bass]) and step(moves[bass]) and before[bass] * moves[bass] > 0
            and pitch_classes(previous) == pitch_classes(following)
            and pitch_classes(previous) != pitch_classes(current)):
        candidates.append({"relation": "passing_six_four_candidate",
                           "bass_steps_semitones": [before[bass], moves[bass]],
                           "explanation": "Basse conjointe dans une même direction entre deux positions d'une même collection: lecture de passage compatible."})
    neighbors = [line for line in current if line != bass and step(before[line])
                 and moves[line] == -before[line]]
    if (before[bass] == moves[bass] == 0 and previous == following and neighbors
            and all(before[line] == 0 or line in neighbors for line in current)
            and pitch_classes(previous) != pitch_classes(current)):
        for candidate in candidates:
            if candidate["relation"] == "cadential_six_four_candidate" and not candidate.get("following_root_position_tonic_compatible"):
                candidate["contextual_support"] = "weaker_than_pedal_neighbor"
                candidate["explanation"] += " Cependant, le retour exact aux lignes précédentes soutient davantage la broderie; aucune arrivée tonique ultérieure compatible n’est observée."
        candidates.append({"relation": "pedal_neighbor_six_four_candidate",
                           "neighbor_lines": neighbors,
                           "explanation": "Basse stable et retour exact des lignes après des broderies conjointes: lecture de pédale compatible."})
    return candidates
