"""Symboles d'accords : analyse, qualités, basse et renversements."""

import pytest

from anamu.tonal.chords import QUALITY_INTERVALS, ChordError, normalize_quality, parse_chord


def test_parse_triads_and_sevenths():
    assert parse_chord("C").root.name == "C"
    assert parse_chord("C").quality == "maj"
    assert parse_chord("Am7").quality == "min7"
    assert parse_chord("G7").quality == "dom7"
    assert parse_chord("F#m7b5").quality == "min7b5"
    assert parse_chord("Bb°7").quality == "dim7"
    assert parse_chord("Cdim").quality == "dim"
    assert parse_chord("Caug").quality == "aug"
    assert parse_chord("Csus4").quality == "sus4"
    assert parse_chord("Dm6").quality == "min6"
    assert parse_chord("Bbmaj7").quality == "maj7"


def test_pitch_class_sets_are_exact():
    assert parse_chord("C").pitch_classes == frozenset({0, 4, 7})
    assert parse_chord("G7").pitch_classes == frozenset({7, 11, 2, 5})
    assert parse_chord("Bb7").pitch_classes == frozenset({10, 2, 5, 8})
    assert parse_chord("F#m7b5").pitch_classes == frozenset({6, 9, 0, 4})
    assert parse_chord("Bb°7").pitch_classes == frozenset({10, 1, 4, 7})
    assert parse_chord("Ebmaj7").pitch_classes == frozenset({3, 7, 10, 2})


def test_bass_and_inversion():
    chord = parse_chord("G7/B")
    assert chord.bass is not None and chord.bass.name == "B"
    assert chord.inversion == 1
    assert chord.is_inverted
    assert parse_chord("C").inversion is None
    assert parse_chord("C/E").inversion == 1
    assert parse_chord("Cmaj7/E").inversion == 1
    assert str(parse_chord("G7/B")) == "G7/B"
    assert str(parse_chord("Am7")) == "Am7"


def test_lowercase_and_accidental_robustness():
    assert parse_chord("bb").root.name == "Bb"
    assert parse_chord("bb").quality == "maj"
    assert parse_chord("bbm").quality == "min"
    assert parse_chord("f#m").quality == "min"
    assert parse_chord("cb7").root.name == "Cb"
    assert parse_chord("c").root.name == "C"
    assert parse_chord("Ebm7").quality == "min7"


def test_quality_normalization_aliases():
    assert normalize_quality("") == "maj"
    assert normalize_quality("m") == "min"
    assert normalize_quality("-7") == "min7"
    assert normalize_quality("ø") == "min7b5"
    assert normalize_quality("+") == "aug"
    assert normalize_quality("M7") == "maj7"
    with pytest.raises(ChordError):
        normalize_quality("weird9")


def test_invalid_symbols_are_rejected():
    with pytest.raises(ChordError):
        parse_chord("")
    with pytest.raises(ChordError):
        parse_chord("H7")
    with pytest.raises(ChordError):
        parse_chord("Cweird")
    with pytest.raises(ChordError):
        parse_chord("C/Db")
    with pytest.raises(ChordError):
        parse_chord("/E")


def test_every_declared_quality_has_intervals():
    for quality in ("maj", "min", "dim", "aug", "dom7", "maj7", "min7", "dim7", "min7b5", "sus2"):
        assert len(QUALITY_INTERVALS[quality]) >= 3
    assert QUALITY_INTERVALS["dom7"] == (0, 4, 7, 10)