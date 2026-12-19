"""Modes, collections et degrés : orthographe exacte et non-chiffrage hors collection."""

import pytest

from anamu.tonal import (
    MODES,
    PitchError,
    degree_alteration,
    degree_name,
    degrees_for_pc,
    diatonic_quality,
    is_diatonic_pc,
    mode_by_name,
    parse_pitch,
    roman_for_degree,
    scale_pcs,
    scale_pitches,
)


def test_mode_registry_and_aliases():
    assert mode_by_name("major") is mode_by_name("ionian")
    assert mode_by_name("natural minor") is mode_by_name("aeolian")
    assert mode_by_name("mineur") is mode_by_name("aeolian")
    assert mode_by_name("harmonic_minor").intervals == (0, 2, 3, 5, 7, 8, 11)
    assert {"ionian", "dorian", "mixolydian", "locrian"} <= set(MODES)
    with pytest.raises(PitchError):
        mode_by_name("quartal")


def test_scale_pcs_for_reference_centers():
    assert scale_pcs(0, "major") == frozenset({0, 2, 4, 5, 7, 9, 11})
    assert scale_pcs(9, "natural_minor") == frozenset({9, 11, 0, 2, 4, 5, 7})
    assert scale_pcs(0, "harmonic_minor") == frozenset({0, 2, 3, 5, 7, 8, 11})
    assert len(scale_pcs(6, "dorian")) == 7


def test_scale_spelling_uses_consecutive_letters():
    assert [p.name for p in scale_pitches(parse_pitch("C"), "major")] == [
        "C",
        "D",
        "E",
        "F",
        "G",
        "A",
        "B",
    ]
    assert [p.name for p in scale_pitches(parse_pitch("Eb"), "major")] == [
        "Eb",
        "F",
        "G",
        "Ab",
        "Bb",
        "C",
        "D",
    ]
    assert [p.name for p in scale_pitches(parse_pitch("B"), "major")] == [
        "B",
        "C#",
        "D#",
        "E",
        "F#",
        "G#",
        "A#",
    ]
    assert [p.name for p in scale_pitches(parse_pitch("C#"), "major")] == [
        "C#",
        "D#",
        "E#",
        "F#",
        "G#",
        "A#",
        "B#",
    ]
    assert [p.name for p in scale_pitches(parse_pitch("A"), "natural_minor")] == [
        "A",
        "B",
        "C",
        "D",
        "E",
        "F",
        "G",
    ]


def test_scale_letters_always_ascend_by_letter():
    for tonic in ("C", "F#", "Ab", "G"):
        pitches = scale_pitches(parse_pitch(tonic), "harmonic_minor")
        letters = [p.letter for p in pitches]
        assert len(set(letters)) == 7
        assert all(p.pc < 12 for p in pitches)


def test_degree_alteration_relative_to_major():
    assert degree_alteration("major", 3) == 0
    assert degree_alteration("natural_minor", 3) == -1
    assert degree_alteration("natural_minor", 6) == -1
    assert degree_alteration("natural_minor", 7) == -1
    assert degree_alteration("harmonic_minor", 7) == 0
    assert degree_alteration("lydian", 4) == 1
    assert degree_alteration("mixolydian", 7) == -1
    with pytest.raises(PitchError):
        degree_alteration("major", 8)


def test_degrees_for_pc_never_forced_outside_collection():
    assert degrees_for_pc(0, "major", 7) == (5,)
    assert degrees_for_pc(0, "major", 1) == ()
    assert degrees_for_pc(0, "major", 6) == ()
    assert degrees_for_pc(7, "major", 6) == (7,)
    assert degrees_for_pc(0, "natural_minor", 8) == (6,)
    assert not is_diatonic_pc(0, "major", 6)


def test_same_pitch_class_reads_differently_per_center():
    assert degrees_for_pc(0, "major", 4) == (3,)
    assert degrees_for_pc(0, "major", 2) == (2,)
    assert degrees_for_pc(4, "major", 4) == (1,)
    assert degrees_for_pc(5, "major", 4) == (7,)
    assert degrees_for_pc(9, "natural_minor", 0) == (3,)
    assert degrees_for_pc(9, "natural_minor", 4) == (5,)


def test_diatonic_quality_by_stacking_the_collection():
    assert diatonic_quality(0, "major", 0) == "maj"
    assert diatonic_quality(0, "major", 2) == "min"
    assert diatonic_quality(0, "major", 4) == "min"
    assert diatonic_quality(0, "major", 5) == "maj"
    assert diatonic_quality(0, "major", 7) == "maj"
    assert diatonic_quality(0, "major", 11, size=3) == "dim"
    assert diatonic_quality(0, "major", 11, size=4) == "min7b5"
    assert diatonic_quality(0, "major", 7, size=4) == "dom7"
    assert diatonic_quality(0, "major", 0, size=4) == "maj7"
    assert diatonic_quality(0, "natural_minor", 1, size=3) is None
    assert diatonic_quality(0, "harmonic_minor", 11, size=4) == "dim7"
    assert diatonic_quality(0, "harmonic_minor", 7, size=3) == "maj"
    assert diatonic_quality(0, "natural_minor", 6, size=3) is None
    with pytest.raises(PitchError):
        diatonic_quality(0, "major", 0, size=5)


def test_degree_and_roman_names():
    assert degree_name(5) == "5"
    assert degree_name(6, -1) == "b6"
    assert degree_name(4, 1) == "#4"
    assert roman_for_degree(5) == "V"
    assert roman_for_degree(2, minor=True) == "ii"
    assert roman_for_degree(6, -1, minor=True) == "bvi"
    assert roman_for_degree(7, -1) == "bVII"
    with pytest.raises(PitchError):
        roman_for_degree(0)