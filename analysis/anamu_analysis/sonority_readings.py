"""Shared literal sonority vocabulary; no key, voice or function is inferred.

The cached pitch-class comparison serves analysis and evaluation of proposed
voicings alike. Registration and the lowest key are evaluated separately.
"""
from functools import lru_cache

from anamu.sonority.incomplete import analyze_completeness
from anamu.sonority.models import Sonority
from anamu.sonority.qualities import ALL_QUALITIES, SPECS, Quality

# Keep the historical names/order, but use the shared voicing vocabulary.
# No second set of chord intervals is maintained for the reading layer.
_HISTORICAL_QUALITIES = {
    "major_triad": Quality.MAJ, "minor_triad": Quality.MIN,
    "diminished_triad": Quality.DIM, "augmented_triad": Quality.AUG,
    "major_minor_seventh_pitch_set": Quality.DOM7,
    "major_seventh": Quality.MAJ7, "minor_seventh": Quality.MIN7,
    "half_diminished_seventh": Quality.HALFDIM7, "diminished_seventh": Quality.DIM7,
    "major_sixth": Quality.MAJ6, "minor_sixth": Quality.MIN6,
}
CHORD_TEMPLATES = {name: SPECS[quality].core for name, quality in _HISTORICAL_QUALITIES.items()}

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
    "minor_major_seventh": "mineur avec septième majeure",
}
_QUALITY_NAMES = {quality: QUALITY_NAMES[name] for name, quality in _HISTORICAL_QUALITIES.items()}
_QUALITY_NAMES[Quality.MINMAJ7] = QUALITY_NAMES['minor_major_seventh']


@lru_cache(maxsize=4096)
def _core_readings(pcs):
    """Reuse completeness evidence, without the library's ranking heuristic."""
    if len(pcs) < 3:
        return ()
    sonority = Sonority.from_keys(pcs)
    rows = []
    for root in pcs:
        for quality in ALL_QUALITIES:
            state = analyze_completeness(sonority, root, quality)
            if state.missing_core:
                continue
            core = tuple(sorted((root + interval) % 12 for interval in SPECS[quality].core))
            additional = tuple(sorted(set(pcs) - set(core)))
            rows.append((root, quality, core, additional, state.extras))
    return tuple(rows)


def observed_core_readings(keys):
    """Every fully observed core, with all other classes still accounted for.

    An extra class is neither erased nor automatically called an ornament.
    A fifth without a third never establishes a complete major/minor core.
    The pure common completeness evaluator also serves proposed voicings.
    """
    if not keys:
        return []
    pcs = tuple(sorted({key % 12 for key in keys}))
    return [{"candidate_root_pitch_class": root, "quality": quality.value,
        "label_fr": PC_NAMES[root] + " " + _QUALITY_NAMES[quality],
        "core_pitch_classes": list(core), "additional_pitch_classes": list(additional),
        "outside_quality_pitch_classes": sorted((root + interval) % 12 for interval in extras),
        "lowest_key_interval_from_candidate_root": (min(keys) - root) % 12,
        "basis": "complete_observed_core_with_other_notes_accounted_for",
        "additional_note_function": "not_assigned"}
        for root, quality, core, additional, extras in _core_readings(pcs)]


def chord_options(keys):
    """Common normalized candidates for literal/complete-core chord streams."""
    exact = named_readings(keys)
    if exact:
        return [{'root_pc': row['candidate_root_pitch_class'],
                 'quality': (_HISTORICAL_QUALITIES[row['pitch_set_template']].value
                             if row['pitch_set_template'] in _HISTORICAL_QUALITIES else 'open_fifth'),
                 'label_fr': row['label_fr'], 'basis': 'exact_attacked_collection',
                 'additional_pitch_classes': []} for row in exact]
    return [{'root_pc': row['candidate_root_pitch_class'], 'quality': row['quality'],
             'label_fr': row['label_fr'], 'basis': 'complete_attacked_core',
             'additional_pitch_classes': row['additional_pitch_classes']}
            for row in observed_core_readings(keys)]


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
