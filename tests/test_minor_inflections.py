"""Inflexions des degrés variables : classification, graphies, signatures."""

import pytest

from anamu.minor.collections import Inflection, MinorError, MinorForm, Pitch, VariableDegree
from anamu.minor.inflections import (
    AUGMENTED_SECOND_PAIR,
    SIGNATURE_INFLECTIONS,
    DegreeInflection,
    InflectionObservation,
    classify_variable_pitch,
    forms_explaining,
    inflection_spelling,
    is_lowered_seventh,
    is_lowered_sixth,
    is_raised_seventh,
    is_raised_sixth,
    signature_inflections,
    spell_variable_degree,
)


def test_spell_variable_degree_a_minor():
    assert spell_variable_degree("A", 6, Inflection.LOWERED) == Pitch("F", 0)
    assert spell_variable_degree("A", 6, Inflection.RAISED) == Pitch("F", 1)
    assert spell_variable_degree("A", 7, Inflection.LOWERED) == Pitch("G", 0)
    assert spell_variable_degree("A", 7, Inflection.RAISED) == Pitch("G", 1)


def test_spell_variable_degree_flat_and_sharp_tonics():
    assert spell_variable_degree("Eb", 6, Inflection.LOWERED).name == "Cb"
    assert spell_variable_degree("Eb", 6, Inflection.RAISED).name == "C"
    assert spell_variable_degree("F#", 7, Inflection.LOWERED).name == "E"
    assert spell_variable_degree("F#", 7, Inflection.RAISED).name == "E#"


def test_inflection_predicates():
    assert is_raised_sixth("A", "F#")
    assert not is_raised_sixth("A", "F")
    assert is_lowered_sixth("A", "F")
    assert is_raised_seventh("A", "G#")
    assert not is_raised_seventh("A", "G")
    assert is_lowered_seventh("A", "G")
    assert is_raised_sixth("C", "A")
    assert is_raised_seventh("C", "B")
    assert is_lowered_sixth("C", "Ab")
    assert is_lowered_seventh("C", "Bb")


def test_classify_variable_pitch_observations():
    obs = classify_variable_pitch("A", "F#", position=3)
    assert obs is not None
    assert obs.inflection == DegreeInflection(6, Inflection.RAISED)
    assert obs.label == "6"
    assert obs.is_raised_sixth
    assert not obs.is_raised_seventh
    assert obs.position == 3
    assert obs.pitch == Pitch("F", 1)
    assert MinorForm.MELODIC_ASC in obs.explaining_forms
    assert MinorForm.NATURAL not in obs.explaining_forms

    obs7 = classify_variable_pitch("A", "G#")
    assert obs7 is not None
    assert obs7.is_raised_seventh
    assert obs7.position is None
    assert set(obs7.explaining_forms) == {MinorForm.HARMONIC, MinorForm.MELODIC_ASC}

    obs_low = classify_variable_pitch("A", "F")
    assert obs_low is not None
    assert obs_low.inflection == DegreeInflection(6, Inflection.LOWERED)
    assert obs_low.explaining_forms == (
        MinorForm.NATURAL,
        MinorForm.HARMONIC,
        MinorForm.MELODIC_DESC,
    )


def test_classify_variable_pitch_returns_none_outside_variable_degrees():
    assert classify_variable_pitch("A", "C") is None
    assert classify_variable_pitch("A", "E") is None
    assert classify_variable_pitch("A", "D") is None
    assert classify_variable_pitch("A", "B") is None
    assert classify_variable_pitch("A", "A") is None


def test_forms_explaining_respects_single_degree():
    raised_sixth = DegreeInflection(6, Inflection.RAISED)
    assert forms_explaining(raised_sixth) == (MinorForm.MELODIC_ASC,)
    raised_seventh = DegreeInflection(7, Inflection.RAISED)
    assert set(forms_explaining(raised_seventh)) == {
        MinorForm.HARMONIC,
        MinorForm.MELODIC_ASC,
    }
    lowered_sixth = DegreeInflection(6, Inflection.LOWERED)
    assert set(forms_explaining(lowered_sixth)) == {
        MinorForm.NATURAL,
        MinorForm.HARMONIC,
        MinorForm.MELODIC_DESC,
    }


def test_signature_inflections():
    assert signature_inflections(MinorForm.NATURAL) == ()
    assert signature_inflections(MinorForm.MELODIC_DESC) == ()
    harmonic_sig = signature_inflections(MinorForm.HARMONIC)
    assert harmonic_sig == (VariableDegree(7, Inflection.RAISED),)
    melodic_sig = signature_inflections(MinorForm.MELODIC_ASC)
    assert len(melodic_sig) == 2
    assert any(d.is_raised_sixth for d in melodic_sig)
    assert any(d.is_raised_seventh for d in melodic_sig)


def test_signature_registry_agrees_with_forms():
    for form, sigs in SIGNATURE_INFLECTIONS.items():
        from anamu.minor.collections import variable_states_for_form

        states = variable_states_for_form(form)
        for variable in sigs:
            assert states[variable.degree] is variable.inflection


def test_augmented_second_pair_is_harmonic_signature():
    assert AUGMENTED_SECOND_PAIR == (8, 11)
    lowered_sixth = DegreeInflection(6, Inflection.LOWERED)
    raised_seventh = DegreeInflection(7, Inflection.RAISED)
    assert lowered_sixth.interval == AUGMENTED_SECOND_PAIR[0]
    assert raised_seventh.interval == AUGMENTED_SECOND_PAIR[1]


def test_inflection_spelling_round_trip():
    observation = DegreeInflection(6, Inflection.RAISED)
    assert inflection_spelling("A", observation) == Pitch("F", 1)
    assert inflection_spelling("C", observation) == Pitch("A", 0)


def test_degree_inflection_validation():
    with pytest.raises(MinorError):
        DegreeInflection(5, Inflection.RAISED)
    assert DegreeInflection(6, Inflection.RAISED).variable.label == "6"
