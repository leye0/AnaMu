"""Chiffres romains, fonctions harmoniques et lectures concurrentes."""

import pytest

from anamu.tonal.chords import parse_chord
from anamu.tonal.function import (
    HarmonicFunction,
    RomanError,
    function_for,
    is_cadence,
    is_compatible,
    parse_roman,
    read_chord,
    read_chord_all,
    readings_for_centers,
    roman_pcs,
)


def test_parse_plain_romans():
    chord = parse_roman("I")
    assert (chord.degree, chord.alteration, chord.quality) == (1, 0, "maj")
    assert parse_roman("ii").quality == "min"
    assert parse_roman("bVI").alteration == -1
    assert parse_roman("#iv°").quality == "dim"
    assert parse_roman("V7").quality == "dom7"
    assert parse_roman("ii7").quality == "min7"
    assert parse_roman("Imaj7").quality == "maj7"
    assert parse_roman("viio6").quality == "dim"
    assert parse_roman("viio6").inversion == 1
    assert parse_roman("V4/3").quality == "dom7"
    assert parse_roman("V4/3").inversion == 2
    assert parse_roman("iiø7").quality == "min7b5"


def test_parse_secondary_targets():
    chord = parse_roman("V/V")
    assert chord.target_is_secondary and chord.target_degree == 5
    assert parse_roman("V7/ii").target_degree == 2
    assert parse_roman("bVII/IV").target_degree == 4
    assert parse_roman("V7/iv").target_minor is True
    assert parse_roman("V4/3").target_degree is None
    assert parse_roman("V/V").label() == "V/V"
    assert parse_roman("V7/ii").label() == "V7/ii"


def test_labels_are_normalised():
    assert parse_roman("V7").label() == "V7"
    assert parse_roman("ii6").label() == "ii6"
    assert parse_roman("V64").label() == "V6/4"
    assert parse_roman("vii°").label() == "vii°"
    assert parse_roman("viio6").label() == "vii°6"
    assert parse_roman("bVI").label() == "bVI"
    assert parse_roman("Imaj7").label() == "Imaj7"


def test_roman_pitch_classes_for_a_tonic():
    assert roman_pcs(parse_roman("V7"), 0) == frozenset({7, 11, 2, 5})
    assert roman_pcs(parse_roman("bVI"), 0) == frozenset({8, 0, 3})
    assert roman_pcs(parse_roman("ii"), 0) == frozenset({2, 5, 9})
    with pytest.raises(RomanError):
        parse_roman("")
    with pytest.raises(RomanError):
        parse_roman("IX")
    with pytest.raises(RomanError):
        parse_roman("Q")


def test_function_table():
    assert function_for(1, "maj", "major") is HarmonicFunction.TONIC
    assert function_for(2, "min", "major") is HarmonicFunction.SUBDOMINANT
    assert function_for(4, "maj", "major") is HarmonicFunction.SUBDOMINANT
    assert function_for(5, "dom7", "major") is HarmonicFunction.DOMINANT
    assert function_for(7, "dim", "major") is HarmonicFunction.DOMINANT
    assert function_for(7, "dom7", "natural_minor") is HarmonicFunction.SUBDOMINANT
    assert function_for(6, "maj", "natural_minor") is HarmonicFunction.TONIC
    with pytest.raises(RomanError):
        function_for(9, "maj", "major")


def test_diatonic_readings_in_c_major():
    assert read_chord(parse_chord("C"), 0, "major").label == "I"
    reading = read_chord(parse_chord("G7"), 0, "major")
    assert reading.status == "observed"
    assert reading.function is HarmonicFunction.DOMINANT
    assert read_chord(parse_chord("Am"), 0, "major").label == "vi"
    assert read_chord(parse_chord("Dm"), 0, "major").function is HarmonicFunction.SUBDOMINANT
    assert read_chord(parse_chord("Bdim"), 0, "major").label == "vii°"


def test_chromatic_chord_is_not_forced_to_a_degree():
    foreign = read_chord(parse_chord("Ab"), 0, "major")
    assert foreign.degree is None
    assert foreign.status == "no_matching_observation"
    assert foreign.function is None
    borrowed = read_chord(parse_chord("Fm"), 0, "major")
    assert borrowed.status == "quality_mismatch"
    assert borrowed.degree == 4


def test_secondary_dominant_reads_as_tonicization():
    reading = read_chord(parse_chord("D7"), 0, "major")
    assert reading.status == "tonicization_candidate"
    assert reading.function is HarmonicFunction.TONICIZATION
    assert reading.target_pc == 7
    assert read_chord(parse_chord("E7"), 0, "major").target_pc == 9
    assert read_chord(parse_chord("A7"), 0, "major").target_pc == 2


def test_a_real_chord_keeps_every_concurrent_reading():
    readings = read_chord_all(parse_chord("Em"), 0, "major")
    assert [r.label for r in readings] == ["iii"]
    readings = read_chord_all(parse_chord("D7"), 0, "major")
    assert readings[0].status == "tonicization_candidate"
    assert readings[1].status == "quality_mismatch"


def test_same_chord_read_across_centers():
    chord = parse_chord("Em")
    readings = readings_for_centers(chord, [(0, "major"), (7, "major"), (9, "natural_minor")])
    assert [r.label for r in readings] == ["iii", "vi", "v"]
    assert [r.function for r in readings] == [
        HarmonicFunction.TONIC,
        HarmonicFunction.TONIC,
        HarmonicFunction.DOMINANT,
    ]
    pivot = parse_chord("Am")
    pivot_readings = readings_for_centers(pivot, [(0, "major"), (9, "natural_minor")])
    assert [r.label for r in pivot_readings] == ["vi", "i"]
    assert all(r.status == "observed" for r in pivot_readings)


def test_compatibility_uses_exact_collections():
    assert is_compatible(parse_chord("Cmaj7"), 0, "major")
    assert not is_compatible(parse_chord("C7"), 0, "major")
    assert is_compatible(parse_chord("Bb"), 0, "mixolydian")
    assert is_compatible(parse_chord("Bdim"), 0, "major")


def test_minor_mode_readings():
    assert read_chord(parse_chord("Am"), 9, "natural_minor").label == "i"
    assert read_chord(parse_chord("F"), 9, "natural_minor").label == "bVI"
    assert read_chord(parse_chord("E7"), 9, "harmonic_minor").status == "observed"
    assert read_chord(parse_chord("E7"), 9, "harmonic_minor").function is HarmonicFunction.DOMINANT
    assert read_chord(parse_chord("Bdim"), 9, "harmonic_minor").label == "ii°"

def _reading(symbol: str, tonic_pc: int, mode: str):
    return read_chord(parse_chord(symbol), tonic_pc, mode)


def test_cadence_needs_a_predecessor():
    assert is_cadence(None, _reading("C", 0, "major")) is False


def test_authentic_cadences_are_recognised():
    assert is_cadence(_reading("G7", 0, "major"), _reading("C", 0, "major")) is True
    assert is_cadence(_reading("G", 0, "major"), _reading("C", 0, "major")) is True
    assert is_cadence(_reading("Bdim", 0, "major"), _reading("C", 0, "major")) is True
    assert is_cadence(_reading("G7", 0, "major"), _reading("Cmaj7", 0, "major")) is True


def test_deceptive_and_weaker_arrivals_are_not_cadences():
    deceptive = is_cadence(_reading("G7", 0, "major"), _reading("Am", 0, "major"))
    assert deceptive is False
    assert is_cadence(_reading("F", 0, "major"), _reading("C", 0, "major")) is False
    assert is_cadence(_reading("C", 0, "major"), _reading("C", 0, "major")) is False
    assert is_cadence(_reading("Dm", 0, "major"), _reading("C", 0, "major")) is False


def test_quality_mismatched_dominant_still_counts_as_cadence():
    minor_dominant = _reading("Gm", 0, "major")
    assert minor_dominant.status == "quality_mismatch"
    assert minor_dominant.degree == 5
    assert minor_dominant.function is HarmonicFunction.DOMINANT
    assert is_cadence(minor_dominant, _reading("C", 0, "major")) is True
    leading_tone_variant = _reading("Bm", 0, "major")
    assert leading_tone_variant.status == "quality_mismatch"
    assert leading_tone_variant.degree == 7
    assert is_cadence(leading_tone_variant, _reading("C", 0, "major")) is True


def test_tonicization_resolving_to_its_target_is_a_cadence():
    dominant = _reading("E7", 9, "natural_minor")
    assert dominant.status == "tonicization_candidate"
    assert dominant.target_pc == 9
    assert is_cadence(dominant, _reading("Am", 9, "natural_minor")) is True
    unresolved = is_cadence(_reading("D7", 0, "major"), _reading("G", 0, "major"))
    assert unresolved is False


def test_foreign_chord_arrival_is_not_a_cadence():
    foreign = _reading("Ab", 0, "major")
    assert is_cadence(_reading("G7", 0, "major"), foreign) is False
    assert is_cadence(foreign, _reading("C", 0, "major")) is False


def test_secondary_dominant_label_names_its_target():
    assert _reading("D7", 0, "major").label == "V7/V"
    assert _reading("E7", 9, "natural_minor").label == "V7/i"
    assert _reading("D7", 9, "natural_minor").label == "V7/bVII"
    assert _reading("A7", 0, "major").label == "V7/ii"
    assert _reading("Bb7", 0, "major").label == "—"


def test_tonic_degree_prevails_over_tonicization_speculation():
    picardy = _reading("D", 2, "dorian")
    assert picardy.status == "quality_mismatch"
    assert picardy.degree == 1
    assert picardy.label == "I"
    from anamu.tonal.function import read_chord_all

    ordered = read_chord_all(parse_chord("D"), 2, "dorian")
    assert ordered[0].degree == 1
    assert ordered[0].label == "I"
    assert any(r.status == "tonicization_candidate" for r in ordered[1:])


def test_sus_quality_keeps_its_marker_in_the_label():
    sus = _reading("Fsus4", 0, "major")
    assert sus.status == "quality_mismatch"
    assert sus.label == "IVsus4"
    assert _reading("Csus2", 0, "major").label == "Isus2"


def test_secondary_roman_pcs_use_the_target_as_temporary_tonic():
    assert roman_pcs(parse_roman("V/V"), 0) == frozenset({2, 6, 9})
    assert roman_pcs(parse_roman("V7/ii"), 0) == frozenset({9, 1, 4, 7})
    assert roman_pcs(parse_roman("bVI"), 0) == frozenset({8, 0, 3})


def test_realize_roman_spells_primary_degrees():
    from anamu.tonal import realize_roman

    assert realize_roman("I", "C").symbol == "C"
    assert realize_roman("V7", "C").symbol == "G7"
    assert realize_roman("bVI", "C").symbol == "Ab"
    assert realize_roman("ii7", "Bb").symbol == "Cm7"
    assert realize_roman("i", "A", "natural_minor").symbol == "Am"


def test_realize_roman_places_inversion_bass():
    from anamu.tonal import realize_roman

    six = realize_roman("ii6", "C")
    assert six.symbol == "Dm/F"
    assert six.bass is not None and six.bass.pc == 5
    four_three = realize_roman("V4/3", "C")
    assert four_three.symbol == "G7/D"
    assert four_three.bass is not None and four_three.bass.pc == 2


def test_realize_roman_handles_secondary_dominants():
    from anamu.tonal import realize_roman

    assert realize_roman("V/V", "C").symbol == "D"
    assert realize_roman("V7/ii", "C").symbol == "A7"
    # V/iv en la mineur : dominante de ré mineur → la
    assert realize_roman("V/iv", "A", "natural_minor").symbol == "A"


def test_realize_roman_round_trips_with_read_chord():
    from anamu.tonal import parse_pitch, realize_roman

    for label, tonic, mode in (
        ("I", "C", "major"),
        ("V7", "C", "major"),
        ("ii6", "C", "major"),
        ("V/V", "C", "major"),
        ("bVI", "C", "natural_minor"),
    ):
        chord = realize_roman(label, tonic, mode)
        reading = read_chord(chord, parse_pitch(tonic).pc, mode)
        assert reading.label == label, (label, reading.label, reading.status)
        assert reading.status in ("observed", "quality_mismatch", "tonicization_candidate")
