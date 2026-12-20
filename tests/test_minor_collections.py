"""Collections mineures : formes, degrés variables et orthographe exacte."""

import pytest

from anamu.minor.collections import (
    FORM_INTERVALS,
    LOWERED_SEVENTH_INTERVAL,
    LOWERED_SIXTH_INTERVAL,
    RAISED_SEVENTH_INTERVAL,
    RAISED_SIXTH_INTERVAL,
    VARIABLE_DEGREES,
    Inflection,
    MinorError,
    MinorForm,
    Pitch,
    VariableDegree,
    degree_for_pitch,
    degree_for_pc,
    degree_interval,
    form_for_variable_states,
    inflection_of_interval,
    interval_for_degree,
    is_variable_degree,
    major_degree_alteration,
    minor_scale,
    parse_pitch,
    pitch_class,
    variable_degree_state,
    variable_states_for_form,
)


def test_parse_pitch_and_spelling():
    assert parse_pitch("C") == Pitch("C", 0)
    assert parse_pitch("F#") == Pitch("F", 1)
    assert parse_pitch("Bb") == Pitch("B", -1)
    assert parse_pitch("Ebb") == Pitch("E", -2)
    assert parse_pitch("fx").alter == 2
    assert parse_pitch("G").name == "G"
    assert parse_pitch("A#").name == "A#"
    with pytest.raises(MinorError):
        parse_pitch("H")
    with pytest.raises(MinorError):
        parse_pitch("Cq")
    with pytest.raises(MinorError):
        parse_pitch("")


def test_pitch_class_derived_from_letter_and_alter():
    assert pitch_class("C") == 0
    assert pitch_class("F#") == 6
    assert pitch_class("Gb") == 6
    assert pitch_class("Bb") == 10
    assert pitch_class(Pitch("A", -1)) == 8


def test_variable_degree_constants():
    assert VARIABLE_DEGREES == (6, 7)
    assert is_variable_degree(6) and is_variable_degree(7)
    assert not is_variable_degree(3)
    assert RAISED_SIXTH_INTERVAL == 9
    assert LOWERED_SIXTH_INTERVAL == 8
    assert RAISED_SEVENTH_INTERVAL == 11
    assert LOWERED_SEVENTH_INTERVAL == 10


def test_form_interval_shapes():
    assert FORM_INTERVALS[MinorForm.NATURAL] == (0, 2, 3, 5, 7, 8, 10)
    assert FORM_INTERVALS[MinorForm.HARMONIC] == (0, 2, 3, 5, 7, 8, 11)
    assert FORM_INTERVALS[MinorForm.MELODIC_ASC] == (0, 2, 3, 5, 7, 9, 11)
    assert FORM_INTERVALS[MinorForm.MELODIC_DESC] == FORM_INTERVALS[MinorForm.NATURAL]


def test_variable_states_per_form():
    natural = variable_states_for_form(MinorForm.NATURAL)
    assert natural == {6: Inflection.LOWERED, 7: Inflection.LOWERED}
    harmonic = variable_states_for_form(MinorForm.HARMONIC)
    assert harmonic == {6: Inflection.LOWERED, 7: Inflection.RAISED}
    melodic_asc = variable_states_for_form(MinorForm.MELODIC_ASC)
    assert melodic_asc == {6: Inflection.RAISED, 7: Inflection.RAISED}
    melodic_desc = variable_states_for_form(MinorForm.MELODIC_DESC)
    assert melodic_desc == {6: Inflection.LOWERED, 7: Inflection.LOWERED}


def test_variable_degree_state_and_labels():
    raised_sixth = variable_degree_state(MinorForm.MELODIC_ASC, 6)
    assert raised_sixth == VariableDegree(6, Inflection.RAISED)
    assert raised_sixth.label == "6"
    assert raised_sixth.is_raised_sixth
    assert not raised_sixth.is_raised_seventh
    assert raised_sixth.interval == 9

    lowered_seventh = variable_degree_state(MinorForm.NATURAL, 7)
    assert lowered_seventh.label == "b7"
    assert not lowered_seventh.is_raised_seventh
    assert lowered_seventh.interval == 10

    with pytest.raises(MinorError):
        VariableDegree(5, Inflection.RAISED)


def test_form_for_variable_states():
    assert form_for_variable_states(Inflection.LOWERED, Inflection.LOWERED) == (
        MinorForm.NATURAL,
        MinorForm.MELODIC_DESC,
    )
    assert form_for_variable_states(Inflection.LOWERED, Inflection.RAISED) == (
        MinorForm.HARMONIC,
    )
    assert form_for_variable_states(Inflection.RAISED, Inflection.RAISED) == (
        MinorForm.MELODIC_ASC,
    )
    assert form_for_variable_states(Inflection.RAISED, Inflection.LOWERED) == ()


def test_interval_and_inflection_round_trip():
    assert interval_for_degree(6, Inflection.RAISED) == 9
    assert interval_for_degree(6, Inflection.LOWERED) == 8
    assert interval_for_degree(7, Inflection.RAISED) == 11
    assert interval_for_degree(7, Inflection.LOWERED) == 10
    assert inflection_of_interval(6, 9) is Inflection.RAISED
    assert inflection_of_interval(6, 8) is Inflection.LOWERED
    assert inflection_of_interval(7, 11) is Inflection.RAISED
    assert inflection_of_interval(7, 10) is Inflection.LOWERED
    with pytest.raises(MinorError):
        inflection_of_interval(6, 4)
    with pytest.raises(MinorError):
        interval_for_degree(3, Inflection.RAISED)


def test_minor_scale_a_minor_forms():
    names = lambda form: [p.name for p in minor_scale("A", form)]
    assert names(MinorForm.NATURAL) == ["A", "B", "C", "D", "E", "F", "G"]
    assert names(MinorForm.HARMONIC) == ["A", "B", "C", "D", "E", "F", "G#"]
    assert names(MinorForm.MELODIC_ASC) == ["A", "B", "C", "D", "E", "F#", "G#"]
    assert names(MinorForm.MELODIC_DESC) == ["A", "B", "C", "D", "E", "F", "G"]


def test_minor_scale_flat_tonic_spelling():
    names = lambda form: [p.name for p in minor_scale("Eb", form)]
    assert names(MinorForm.NATURAL) == ["Eb", "F", "Gb", "Ab", "Bb", "Cb", "Db"]
    assert names(MinorForm.HARMONIC) == ["Eb", "F", "Gb", "Ab", "Bb", "Cb", "D"]
    assert names(MinorForm.MELODIC_ASC) == ["Eb", "F", "Gb", "Ab", "Bb", "C", "D"]


def test_minor_scale_sharp_tonic_spelling():
    names = lambda form: [p.name for p in minor_scale("F#", form)]
    assert names(MinorForm.NATURAL) == ["F#", "G#", "A", "B", "C#", "D", "E"]
    assert names(MinorForm.HARMONIC) == ["F#", "G#", "A", "B", "C#", "D", "E#"]
    assert names(MinorForm.MELODIC_ASC) == ["F#", "G#", "A", "B", "C#", "D#", "E#"]


def test_degree_for_pitch_in_and_out_of_collection():
    assert degree_for_pitch("A", MinorForm.NATURAL, "C") == 3
    assert degree_for_pitch("A", MinorForm.NATURAL, "F") == 6
    assert degree_for_pitch("A", MinorForm.NATURAL, "G") == 7
    assert degree_for_pitch("A", MinorForm.HARMONIC, "G#") == 7
    assert degree_for_pitch("A", MinorForm.HARMONIC, "G") is None
    assert degree_for_pitch("A", MinorForm.MELODIC_ASC, "F#") == 6
    assert degree_for_pitch("A", MinorForm.MELODIC_ASC, "F") is None
    assert degree_for_pitch("C", MinorForm.NATURAL, "Bb") == 7
    assert degree_for_pitch("C", MinorForm.NATURAL, "A#") is None


def test_degree_for_pc_accepts_enharmonic_class():
    assert degree_for_pc(9, MinorForm.NATURAL, 5) == (6,)
    assert degree_for_pc(9, MinorForm.MELODIC_ASC, 6) == (6,)
    assert degree_for_pc(0, MinorForm.NATURAL, 10) == (7,)
    assert degree_for_pc(0, MinorForm.NATURAL, 11) == ()


def test_degree_interval_and_major_alteration():
    assert degree_interval("A", "F") == 8
    assert degree_interval("A", "F#") == 9
    assert degree_interval("A", "G") == 10
    assert degree_interval("A", "G#") == 11
    assert major_degree_alteration(3, 3) == -1
    assert major_degree_alteration(6, 9) == 0
    assert major_degree_alteration(7, 10) == -1
    with pytest.raises(MinorError):
        major_degree_alteration(8, 0)
