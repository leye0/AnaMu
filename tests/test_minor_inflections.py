"""Inflexions hors union des formes et hors degrés variables 6/7."""

from anamu.minor.collections import FORM_INTERVALS, MinorForm, Pitch, minor_scale
from anamu.minor.inflections import (
    InflectionQualifier,
    OutsideDegreeInflection,
    OutsideInflectionObservation,
    classify_outside_pitch,
    classify_variable_pitch,
    degree_by_letter,
    outside_inflection_name,
    outside_qualifications,
)


def test_bb_in_a_minor_is_lowered_second_without_form_degree():
    observation = classify_outside_pitch("A", "Bb")
    assert observation is not None
    assert observation.name == "lowered_second"
    assert observation.label == "lowered_second"
    assert observation.degree == 2
    assert observation.alteration == -1
    assert observation.pitch == Pitch("B", -1)
    assert observation.interval_from_tonic == 1
    assert observation.qualifier is InflectionQualifier.CHROMATIC
    assert observation.qualifications == (InflectionQualifier.CHROMATIC,)
    assert observation.explaining_forms == ()
    assert observation.degree_in_form is None
    # Distinct d'un degré variable : aucune classification 6/7.
    assert classify_variable_pitch("A", "Bb") is None


def test_enharmonic_a_sharp_and_bb_have_different_names():
    a_sharp = classify_outside_pitch("A", "A#")
    b_flat = classify_outside_pitch("A", "Bb")
    assert a_sharp is not None and b_flat is not None
    # Même classe de hauteur, graphies et noms distincts.
    assert a_sharp.pitch.pc == b_flat.pitch.pc
    assert a_sharp.interval_from_tonic == b_flat.interval_from_tonic == 1
    assert a_sharp.name == "raised_tonic"
    assert b_flat.name == "lowered_second"
    assert a_sharp.name != b_flat.name
    assert a_sharp.degree == 1 and b_flat.degree == 2


def test_c_sharp_is_raised_third_borrowed_from_major():
    observation = classify_outside_pitch("A", "C#")
    assert observation is not None
    assert observation.name == "raised_third"
    assert observation.degree == 3
    assert observation.alteration == 1
    assert observation.qualifier is InflectionQualifier.BORROWED_FROM_MAJOR
    assert observation.qualifier == "borrowed_from_major"
    assert observation.is_borrowed_from_major
    assert not observation.is_chromatic
    assert observation.explaining_forms == ()
    assert observation.degree_in_form is None


def test_d_sharp_is_raised_fourth_chromatic():
    observation = classify_outside_pitch("A", "D#")
    assert observation is not None
    assert observation.name == "raised_fourth"
    assert observation.degree == 4
    assert observation.alteration == 1
    assert observation.qualifier is InflectionQualifier.CHROMATIC
    assert observation.qualifier == "chromatic"
    assert observation.is_chromatic
    assert not observation.is_borrowed_from_major


def test_borrowed_from_major_only_when_major_homonymous_degree_matches():
    # Seul le degré majeur homonyme (altération nulle) autorise l'emprunt.
    assert outside_qualifications(3, 4) == (InflectionQualifier.BORROWED_FROM_MAJOR,)
    assert outside_qualifications(4, 6) == (InflectionQualifier.CHROMATIC,)
    assert outside_qualifications(2, 1) == (InflectionQualifier.CHROMATIC,)
    assert outside_qualifications(1, 1) == (InflectionQualifier.CHROMATIC,)


def test_other_outside_spellings_named_by_letter_and_alteration():
    assert outside_inflection_name("A", "Db") == "lowered_fourth"
    assert outside_inflection_name("A", "Eb") == "lowered_fifth"
    # Même classe de hauteur que C# (intervalle 4), nom différent par la lettre.
    assert outside_inflection_name("A", "C#") != outside_inflection_name("A", "Db")
    assert degree_by_letter("A", "Eb") == 5
    assert degree_by_letter("A", "Bb") == 2


def test_stable_and_variable_degrees_are_not_outside_inflections():
    # Degrés stables 1-5 : intervalles de l'union des formes.
    for pitch in ("A", "B", "C", "D", "E"):
        assert classify_outside_pitch("A", pitch) is None
    # Degrés variables 6/7 (intervalles 8, 9, 10, 11) : classification inchangée.
    variables = {"F": "b6", "F#": "6", "G": "b7", "G#": "7", "Gb": "6", "Fx": "b7"}
    for pitch, label in variables.items():
        assert classify_outside_pitch("A", pitch) is None
        variable = classify_variable_pitch("A", pitch)
        assert variable is not None
        assert variable.label == label


def test_outside_position_is_preserved():
    observation = classify_outside_pitch("A", "Bb", position=4)
    assert observation is not None
    assert observation.position == 4
    assert observation.summary()["position"] == 4


def test_concurrent_qualifications_are_preserved():
    """Plusieurs qualifications portées ne sont jamais écrasées en une seule."""
    observation = OutsideInflectionObservation(
        inflection=OutsideDegreeInflection(3, 1),
        pitch=Pitch("C", 1),
        qualifier=InflectionQualifier.BORROWED_FROM_MAJOR,
        qualifications=(
            InflectionQualifier.BORROWED_FROM_MAJOR,
            InflectionQualifier.CHROMATIC,
        ),
    )
    assert observation.qualifications == (
        InflectionQualifier.BORROWED_FROM_MAJOR,
        InflectionQualifier.CHROMATIC,
    )
    assert observation.qualifier is InflectionQualifier.BORROWED_FROM_MAJOR
    assert observation.summary()["qualifications"] == ["borrowed_from_major", "chromatic"]


def test_no_minor_form_is_extended_by_outside_inflections():
    for form in MinorForm:
        scale_pitches = minor_scale("A", form)
        assert Pitch("B", -1) not in scale_pitches
        assert Pitch("C", 1) not in scale_pitches
        assert Pitch("D", 1) not in scale_pitches
    union = {interval for intervals in FORM_INTERVALS.values() for interval in intervals}
    assert union == {0, 2, 3, 5, 7, 8, 9, 10, 11}
