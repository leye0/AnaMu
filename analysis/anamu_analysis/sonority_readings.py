"""Shared literal sonority vocabulary; no key, voice or function is inferred.

The cached pitch-class comparison serves analysis and evaluation of proposed
voicings alike. Registration and the lowest key are evaluated separately.
"""
from functools import lru_cache


CHORD_TEMPLATES = {
    "major_triad": (0, 4, 7), "minor_triad": (0, 3, 7),
    "diminished_triad": (0, 3, 6), "augmented_triad": (0, 4, 8),
    "major_minor_seventh_pitch_set": (0, 4, 7, 10),
    "major_seventh": (0, 4, 7, 11), "minor_seventh": (0, 3, 7, 10),
    "half_diminished_seventh": (0, 3, 6, 10), "diminished_seventh": (0, 3, 6, 9),
    "major_sixth": (0, 4, 7, 9), "minor_sixth": (0, 3, 7, 9),
}

PC_NAMES = ("Do", "Do♯/Ré♭", "Ré", "Ré♯/Mi♭", "Mi", "Fa",
            "Fa♯/Sol♭", "Sol", "Sol♯/La♭", "La", "La♯/Si♭", "Si")
QUALITY_NAMES = {
    "major_triad": "majeur", "minor_triad": "mineur",
    "diminished_triad": "diminué", "augmented_triad": "augmenté",
    "major_minor_seventh_pitch_set": "septième majeure-mineure",
    "major_seventh": "septième majeure", "minor_seventh": "septième mineure",
    "half_diminished_seventh": "demi-diminué", "diminished_seventh": "septième diminuée",
    "major_sixth": "majeur avec sixte", "minor_sixth": "mineur avec sixte",
    "open_fifth": "quinte sans tierce",
}


@lru_cache(maxsize=4096)
def _pitch_set_readings(pcs):
    """Return every exact match, including symmetric/relative alternatives."""
    return tuple((root, name) for root in range(12)
                 for name, template in CHORD_TEMPLATES.items()
                 if set(pcs) == {(root + interval) % 12 for interval in template})


def sonority_readings(keys):
    """Historical candidate contract, with the same order and all alternatives."""
    if not keys:
        return []
    pcs = tuple(sorted({key % 12 for key in keys}))
    bass = min(keys) % 12
    return [{"pitch_set_template": name, "candidate_root_pitch_class": root,
             "lowest_key_interval_from_candidate_root": (bass - root) % 12}
            for root, name in _pitch_set_readings(pcs)]


def named_readings(keys):
    """Name collections, including open fifths, without claiming a function.

    An open fifth is deliberately not completed to a major/minor triad.
    Enharmonic alternatives are display conventions, not recovered spelling.
    """
    rows = sonority_readings(keys)
    pcs = {key % 12 for key in keys}
    if len(pcs) == 2:
        rows += [{"pitch_set_template": "open_fifth", "candidate_root_pitch_class": root,
                  "lowest_key_interval_from_candidate_root": (min(keys) - root) % 12}
                 for root in sorted(pcs) if pcs == {root, (root + 7) % 12}]
    return [dict(row, label_fr=PC_NAMES[row["candidate_root_pitch_class"]] + " " +
                 QUALITY_NAMES[row["pitch_set_template"]]) for row in rows]
