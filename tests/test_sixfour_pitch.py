"""Graphies exactes et intervalles écrits — tests H07."""

import pytest

from anamu.sixfour.pitch import (
    Pitch,
    PitchError,
    enharmonic_pair,
    parse_pitch,
    written_interval,
)


def test_parse_pitch_registered_spelling():
    assert parse_pitch("C4") == Pitch("C", 0, 4)
    assert parse_pitch("F#3") == Pitch("F", 1, 3)
    assert parse_pitch("Bb5") == Pitch("B", -1, 5)
    assert parse_pitch("Ebb4") == Pitch("E", -2, 4)
    assert parse_pitch("Gx2").alter == 2
    assert parse_pitch("C4").full_name == "C4"
    assert parse_pitch("A#3").name == "A#"
    with pytest.raises(PitchError):
        parse_pitch("H4")
    with pytest.raises(PitchError):
        parse_pitch("Cq")
    with pytest.raises(PitchError):
        parse_pitch("C")
    with pytest.raises(PitchError):
        parse_pitch("")


def test_midi_and_pc_derived():
    assert parse_pitch("C4").midi == 60
    assert parse_pitch("G3").midi == 55
    assert parse_pitch("C4").pc == 0
    assert parse_pitch("F#3").pc == 6
    assert parse_pitch("Gb3").pc == 6
    assert parse_pitch("Bb3").pc == 10


def test_written_interval_numbers_and_quality():
    g3 = parse_pitch("G3")
    c4 = parse_pitch("C4")
    e4 = parse_pitch("E4")
    d4 = parse_pitch("D4")
    fourth = written_interval(g3, c4)
    assert fourth.number == 4
    assert fourth.semitones == 5
    assert "quarte" in fourth.label
    sixth = written_interval(g3, e4)
    assert sixth.number == 6
    assert sixth.semitones == 9
    assert "sixte" in sixth.label
    fifth = written_interval(g3, d4)
    assert fifth.number == 5
    assert fifth.direction == 1
    second = written_interval(g3, parse_pitch("A3"))
    assert second.number == 2


def test_written_interval_keeps_letter_number_over_enharmony():
    c4 = parse_pitch("C4")
    fsharp4 = parse_pitch("F#4")
    wi = written_interval(c4, fsharp4)
    assert wi.number == 4
    assert wi.semitones == 6
    assert "augmentée" in wi.label


def test_enharmonic_pair_distinguishes_spelling():
    assert enharmonic_pair(parse_pitch("F#4"), parse_pitch("Gb4"))
    assert not enharmonic_pair(parse_pitch("F#4"), parse_pitch("F#4"))
    assert not enharmonic_pair(parse_pitch("F#4"), parse_pitch("F4"))
