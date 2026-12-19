"""Hauteurs : graphie, classes et enharmonie."""

import pytest

from anamu.tonal import Pitch, PitchError, parse_pitch, pc_to_name, semitones, spellings_for_pc


def test_parse_simple_letter_and_accidentals():
    assert parse_pitch("C").pc == 0
    assert parse_pitch("f#").pc == 6
    assert parse_pitch("Bb").pc == 10
    assert parse_pitch("Ebb").pc == 2
    assert parse_pitch("Fx").pc == 7
    assert parse_pitch("C##").pc == 2


def test_spelling_is_preserved():
    assert parse_pitch("D#").name == "D#"
    assert parse_pitch("Eb").name == "Eb"
    assert parse_pitch("B#").pc == 0
    assert parse_pitch("Cb").pc == 11


def test_octave_is_optional_and_carried():
    assert parse_pitch("C4").octave == 4
    assert parse_pitch("G#-1").octave == -1
    assert parse_pitch("A").octave is None
    assert str(parse_pitch("C#5")) == "C#5"


def test_enharmonic_selection_prefers_requested_side():
    sharp = parse_pitch("F#")
    assert sharp.enharmonic().name == "F#"
    assert sharp.enharmonic().pc == sharp.pc
    assert parse_pitch("F#").enharmonic(prefer_flats=True).name == "Gb"
    assert parse_pitch("Gb").enharmonic().name == "F#"
    assert parse_pitch("B#").enharmonic().name == "C"
    assert parse_pitch("Cb").enharmonic(prefer_flats=True).name == "B"


def test_spellings_cover_both_sides_of_a_class():
    names = {p.name for p in spellings_for_pc(6)}
    assert {"F#", "Gb"} <= names
    assert {p.name for p in spellings_for_pc(0)} == {"C"}
    assert {p.name for p in spellings_for_pc(1)} == {"C#", "Db"}


def test_pc_to_name_prefers_natural_then_simple():
    assert pc_to_name(0) == "C"
    assert pc_to_name(11) == "B"
    assert pc_to_name(1) == "C#"
    assert pc_to_name(1) == pc_to_name(1, prefer_flats=False)
    assert pc_to_name(6, prefer_flats=True) == "Gb"


def test_semitones_with_and_without_octaves():
    assert semitones(parse_pitch("C"), parse_pitch("G")) == 7
    assert semitones(parse_pitch("G"), parse_pitch("C")) == 5
    assert semitones(parse_pitch("C4"), parse_pitch("C5")) == 12
    assert semitones(parse_pitch("C4"), parse_pitch("B3")) == -1


def test_transposition_keeps_letter_graphy():
    assert parse_pitch("C").transposed(1).name == "C#"
    assert parse_pitch("E").transposed(-1).name == "Eb"


def test_invalid_entries_are_rejected():
    with pytest.raises(PitchError):
        parse_pitch("")
    with pytest.raises(PitchError):
        parse_pitch("H")
    with pytest.raises(PitchError):
        parse_pitch("Cq")
    with pytest.raises(PitchError):
        Pitch("C", 9)
    with pytest.raises(PitchError):
        spellings_for_pc(13)