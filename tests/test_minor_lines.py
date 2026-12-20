"""Suivi des degrés variables : convention classique et usages non classiques.

La classification ``LineUsage`` est distincte de ``ConventionState`` : elle
nomme uniquement le bidirectionnel jazz observé et l'emprunt dorien, sans
supprimer les divergences nommées ni attribuer de style non observé.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analysis"))

import json

import pytest

from anamu.minor.collections import Inflection, MinorError, MinorForm, Pitch
from anamu.minor.evidence import DistinctivenessState, validate_raised_sixth
from anamu.minor.lines import (
    ConventionState,
    Direction,
    LineNote,
    LineUsage,
    follow_chromatic_inflections,
    follow_outside_inflections,
    follow_variable_degrees,
    parse_line_note,
    track_line,
)

JAZZ_LINE = [
    "A3", "B3", "C4", "D4", "E4", "F#4", "G#4", "A4",
    "G#4", "F#4", "E4", "D4", "C4", "B3", "A3",
]
CLASSICAL_LINE = [
    "A3", "B3", "C4", "D4", "E4", "F#4", "G#4", "A4",
    "G4", "F4", "E4", "D4", "C4", "B3", "A3",
]
DORIAN_LINE = ["A3", "B3", "C4", "D4", "E4", "F#4", "G4", "A4"]


def test_parse_line_note_with_and_without_octave():
    assert parse_line_note("A") == LineNote(Pitch("A", 0), None)
    assert parse_line_note("F#4") == LineNote(Pitch("F", 1), 4)
    assert parse_line_note("Bb3").octave == 3
    assert parse_line_note("C#-1").octave == -1
    with pytest.raises(MinorError):
        parse_line_note("H2")
    with pytest.raises(MinorError):
        parse_line_note("")


def test_track_line_ascending_melodic_minor_a():
    """Montée classique A B C D E F# G# A — sixte et sensible haussées."""
    analysis = track_line(["A3", "B3", "C4", "D4", "E4", "F#4", "G#4", "A4"], "A")
    assert analysis.tonic == Pitch("A", 0)
    assert len(analysis.steps) == 8
    assert analysis.convention is ConventionState.FOLLOWS
    assert analysis.is_classical_melodic
    assert len(analysis.raised_sixths) == 1
    assert len(analysis.raised_sevenths) == 1
    assert len(analysis.lowered_sixths) == 0
    assert len(analysis.lowered_sevenths) == 0
    assert analysis.divergences == ()

    sixth = analysis.raised_sixths[0]
    assert sixth.position == 5
    assert sixth.pitch == Pitch("F", 1)
    seventh = analysis.raised_sevenths[0]
    assert seventh.position == 6
    assert seventh.pitch == Pitch("G", 1)


def test_track_line_descending_melodic_minor_a():
    """Descente classique A G F E D C B A — sous-tonique et sixte basse."""
    analysis = track_line(["A4", "G4", "F4", "E4", "D4", "C4", "B3", "A3"], "A")
    assert analysis.convention is ConventionState.FOLLOWS
    assert analysis.is_classical_melodic
    assert len(analysis.lowered_sixths) == 1
    assert len(analysis.lowered_sevenths) == 1
    assert len(analysis.raised_sixths) == 0
    assert len(analysis.raised_sevenths) == 0
    assert analysis.divergences == ()


def test_track_line_follows_variable_degrees_note_by_note():
    """Les inflexions sont suivies note à note, avec position et graphie."""
    events = follow_variable_degrees(
        ["A3", "B3", "C4", "D4", "E4", "F#4", "G#4", "A4", "G4", "F4", "E4"], "A"
    )
    labels = [e.label for e in events]
    assert labels == ["6", "7", "b7", "b6"]
    positions = [e.position for e in events]
    assert positions == [5, 6, 8, 9]
    assert events[0].pitch == Pitch("F", 1)
    assert events[2].pitch == Pitch("G", 0)


def test_track_line_directions_with_octave():
    analysis = track_line(["C4", "E4", "G4", "F4", "D4", "C4"], "C")
    directions = [s.direction for s in analysis.steps]
    assert directions == [
        Direction.ORIGIN,
        Direction.ASCENDING,
        Direction.ASCENDING,
        Direction.DESCENDING,
        Direction.DESCENDING,
        Direction.DESCENDING,
    ]
    assert len(analysis.segments) == 3
    assert analysis.segments[0].direction is Direction.ORIGIN
    assert analysis.segments[1].direction is Direction.ASCENDING
    assert analysis.segments[2].direction is Direction.DESCENDING


def test_track_line_directions_without_octave_shortest_interval():
    """Sans octave, l'intervalle le plus court décide (C→B = descendante)."""
    analysis = track_line(["C", "D", "E", "B", "A", "G"], "C")
    directions = [s.direction for s in analysis.steps]
    assert directions[1] is Direction.ASCENDING
    assert directions[2] is Direction.ASCENDING
    assert directions[3] is Direction.DESCENDING
    assert directions[4] is Direction.DESCENDING


def test_track_line_divergence_lowered_sixth_in_ascending_run():
    """Montée avec sixte basse : divergence nommée, jamais corrigée."""
    analysis = track_line(["A3", "B3", "C4", "D4", "E4", "F4", "G4", "A4"], "A")
    assert analysis.convention is ConventionState.DIVERGES
    assert not analysis.is_classical_melodic
    assert "lowered_sixth_in_ascending_run" in analysis.divergences
    assert "lowered_seventh_in_ascending_run" in analysis.divergences
    assert len(analysis.raised_sixths) == 0


def test_track_line_divergence_raised_seventh_in_descending_run():
    """Descente avec sensible haussée (mineur harmonique descendant)."""
    analysis = track_line(["A4", "G#4", "F4", "E4", "D4", "C4", "B3", "A3"], "A")
    assert analysis.convention is ConventionState.DIVERGES
    assert not analysis.is_classical_melodic
    assert "raised_seventh_in_descending_run" in analysis.divergences
    assert len(analysis.raised_sevenths) == 1


def test_track_line_harmonic_minor_both_directions():
    """Mineur harmonique : sensible haussée montée et descente, sixte basse."""
    analysis = track_line(
        ["A3", "B3", "C4", "D4", "E4", "F4", "G#4", "A4", "G#4", "F4", "E4"], "A"
    )
    assert len(analysis.raised_sevenths) == 2
    assert len(analysis.lowered_sixths) == 2
    assert analysis.convention is ConventionState.DIVERGES
    assert "raised_seventh_in_descending_run" in analysis.divergences


def test_track_line_no_variable_degrees():
    analysis = track_line(["A3", "B3", "C4", "D4", "E4"], "A")
    assert analysis.convention is ConventionState.NO_VARIABLE_DEGREES
    assert analysis.variable_events == ()
    assert not analysis.is_classical_melodic


def test_track_line_whole_line_forms():
    """Une ligne mélodique complète révèle les formes qui l'expliquent."""
    # A B C D E F# G# A — toutes hauteurs du mélodique ascendant.
    analysis = track_line(["A3", "B3", "C4", "D4", "E4", "F#4", "G#4", "A4"], "A")
    assert analysis.whole_line_forms == (MinorForm.MELODIC_ASC,)
    # A G F E D C B A — naturel / mélodique descendant.
    descent = track_line(["A4", "G4", "F4", "E4", "D4", "C4", "B3", "A3"], "A")
    assert set(descent.whole_line_forms) == {MinorForm.NATURAL, MinorForm.MELODIC_DESC}


def test_track_line_segment_forms_differ_by_direction():
    """Montée mélodique et descente naturelle : formes par segment distinctes."""
    analysis = track_line(
        ["A3", "B3", "C4", "D4", "E4", "F#4", "G#4", "A4", "G4", "F4"], "A"
    )
    ascending_forms = analysis.segment_forms[1]
    assert MinorForm.MELODIC_ASC in ascending_forms
    descending_forms = analysis.segment_forms[2]
    assert MinorForm.MELODIC_DESC in descending_forms
    assert MinorForm.MELODIC_ASC not in descending_forms


def test_track_line_empty_raises():
    with pytest.raises(MinorError):
        track_line([], "A")


def test_track_line_repeated_pitch_is_repeat_direction():
    analysis = track_line(["A3", "A3", "B3"], "A")
    assert analysis.steps[1].direction is Direction.REPEAT
    assert analysis.steps[2].direction is Direction.ASCENDING


def test_track_line_flat_tonic_line():
    """Do mineur : sixte basse La bémol, sixte haussée La naturel."""
    analysis = track_line(["C4", "D4", "Eb4", "F4", "G4", "A4", "B4", "C5"], "C")
    assert len(analysis.raised_sixths) == 1
    assert analysis.raised_sixths[0].pitch == Pitch("A", 0)
    assert len(analysis.raised_sevenths) == 1
    assert analysis.raised_sevenths[0].pitch == Pitch("B", 0)
    assert analysis.convention is ConventionState.FOLLOWS

    natural = track_line(["C5", "Bb4", "Ab4", "G4", "F4", "Eb4", "D4", "C4"], "C")
    assert natural.lowered_sixths[0].pitch == Pitch("A", -1)
    assert natural.lowered_sevenths[0].pitch == Pitch("B", -1)
    assert natural.convention is ConventionState.FOLLOWS


def test_line_analysis_summary_serialisable():
    analysis = track_line(["A3", "B3", "C4", "D4", "E4", "F#4", "G#4", "A4"], "A")
    summary = analysis.summary()
    assert summary["tonic"] == "A"
    assert summary["raised_sixth_count"] == 1
    assert summary["raised_seventh_count"] == 1
    assert summary["convention"] == "follows_classical_convention"
    assert summary["usage"] is None
    assert summary["is_classical_melodic"] is True
    assert summary["whole_line_forms"] == ["melodic_asc"]


def test_line_step_variable_flags():
    analysis = track_line(["A3", "F#4", "G#4", "C4"], "A")
    assert not analysis.steps[0].is_variable
    assert analysis.steps[1].is_raised_sixth
    assert analysis.steps[2].is_raised_seventh
    assert analysis.steps[3].variable is None
    assert analysis.steps[1].degree_in_form[MinorForm.MELODIC_ASC] == 6
    assert analysis.steps[1].degree_in_form[MinorForm.NATURAL] is None


def test_tritone_without_octave_is_ambiguous_never_ascending():
    """Triton sans octave : direction ambiguë nommée, jamais ascendante."""
    for notes in (["A", "Eb"], ["Eb", "A"], ["A", "D#"], ["F#", "C"]):
        analysis = track_line(notes, "A")
        assert analysis.steps[1].direction is Direction.AMBIGUOUS
        assert analysis.steps[1].direction is not Direction.ASCENDING
        assert analysis.steps[1].direction is not Direction.DESCENDING


def test_tritone_with_explicit_octaves_decided_by_absolute_pitch():
    """Avec octaves explicites, le triton est tranché par la hauteur."""
    up = track_line(["A3", "Eb4"], "A")
    assert up.steps[1].direction is Direction.ASCENDING
    down = track_line(["A4", "Eb4"], "A")
    assert down.steps[1].direction is Direction.DESCENDING
    assert up.summary()["ambiguous_step_count"] == 0
    assert down.summary()["ambiguous_step_positions"] == []


def test_tritone_with_partial_octave_information_is_ambiguous():
    """Une octave manquante d'un seul côté laisse le triton ambigu."""
    assert track_line(["A", "Eb3"], "A").steps[1].direction is Direction.AMBIGUOUS
    assert track_line(["A3", "Eb"], "A").steps[1].direction is Direction.AMBIGUOUS


def test_non_tritone_without_octave_uses_shortest_pitch_class_interval():
    """Hors triton, l'intervalle le plus court en classes de hauteur décide."""
    assert track_line(["C", "D"], "C").steps[1].direction is Direction.ASCENDING
    assert track_line(["C", "B"], "C").steps[1].direction is Direction.DESCENDING
    assert track_line(["C", "G"], "C").steps[1].direction is Direction.DESCENDING
    assert track_line(["G", "C"], "C").steps[1].direction is Direction.ASCENDING
    assert track_line(["A", "E"], "A").steps[1].direction is Direction.DESCENDING
    assert track_line(["A", "F"], "A").steps[1].direction is Direction.DESCENDING


def test_ambiguous_step_belongs_to_no_oriented_segment():
    """Un pas ambigu n'appartient à aucun segment ascendant ou descendant."""
    analysis = track_line(["A", "Eb", "F#", "G#"], "A")
    assert analysis.steps[1].direction is Direction.AMBIGUOUS
    ambiguous_segments = [s for s in analysis.segments if s.direction is Direction.AMBIGUOUS]
    assert len(ambiguous_segments) == 1
    assert ambiguous_segments[0].start == 1
    assert ambiguous_segments[0].end == 1
    assert not ambiguous_segments[0].is_ascending_run
    assert not ambiguous_segments[0].is_descending_run
    for segment in analysis.segments:
        if segment.is_ascending_run or segment.is_descending_run:
            assert 1 not in range(segment.start, segment.end + 1) or segment.start > 1


def test_ambiguous_step_triggers_no_assumed_direction_divergence():
    """Aucune divergence fondée sur une direction supposée pour un pas ambigu."""
    analysis = track_line(["A", "Eb"], "A")
    assert analysis.convention is ConventionState.NO_VARIABLE_DEGREES
    assert analysis.divergences == ()
    # Le pas ambigu ne confond pas l'inflexion suivante : F (b6) en montée
    # reste une divergence portée par sa propre direction ascendante.
    stepped = track_line(["A", "Eb", "F"], "A")
    assert stepped.steps[1].direction is Direction.AMBIGUOUS
    assert stepped.steps[2].direction is Direction.ASCENDING
    assert stepped.divergences == ("lowered_sixth_in_ascending_run",)


def test_ambiguous_steps_exposed_in_summary():
    """Le résumé sérialisable expose nombre et positions des pas ambigus."""
    analysis = track_line(["A", "Eb", "F#"], "A")
    summary = analysis.summary()
    assert summary["ambiguous_step_count"] == 1
    assert summary["ambiguous_step_positions"] == [1]
    assert [s.index for s in analysis.ambiguous_steps] == [1]
    clean = track_line(["A3", "B3", "C4"], "A").summary()
    assert clean["ambiguous_step_count"] == 0
    assert clean["ambiguous_step_positions"] == []


# --- Classification d'usage non classique (distincte de la convention) ---


def test_bidirectional_jazz_usage_when_raised_degrees_in_both_directions():
    """6↑ et 7↑ en montée et en descente : usage bidirectionnel nommé."""
    analysis = track_line(JAZZ_LINE, "A")
    assert analysis.usage is LineUsage.BIDIRECTIONAL_JAZZ_MELODIC
    # Distinct de la convention classique, sans l'effacer ni la corriger.
    assert analysis.convention is ConventionState.DIVERGES
    assert set(analysis.divergences) == {
        "raised_sixth_in_descending_run",
        "raised_seventh_in_descending_run",
    }
    assert not analysis.is_classical_melodic
    ascending = [s for s in analysis.segments if s.is_ascending_run]
    descending = [s for s in analysis.segments if s.is_descending_run]
    assert ascending and descending
    assert {e.label for e in ascending[0].variable_events} == {"6", "7"}
    assert {e.label for e in descending[0].variable_events} == {"7", "6"}


def test_dorian_borrowing_usage_with_raised_sixth_and_lowered_seventh():
    """6↑ avec sous-tonique : emprunt dorien nommé."""
    analysis = track_line(DORIAN_LINE, "A")
    assert analysis.usage is LineUsage.DORIAN_BORROWING
    assert analysis.convention is ConventionState.DIVERGES
    assert analysis.divergences == ("lowered_seventh_in_ascending_run",)


def test_dorian_usage_preserves_evidence_competing_explanations():
    """L'usage dorien ne supprime pas compatible_with_dorian au niveau evidence."""
    analysis = track_line(DORIAN_LINE, "A")
    evidence = validate_raised_sixth(analysis)
    assert analysis.usage is LineUsage.DORIAN_BORROWING
    assert evidence.state is DistinctivenessState.COMPATIBLE_DORIEN
    assert evidence.state.value == "compatible_with_dorian"


def test_dorian_borrowing_also_when_both_directions_carry_b7():
    """6↑ montant et descendant avec b7 des deux côtés : dorien, pas jazz."""
    analysis = track_line(
        ["A3", "B3", "C4", "D4", "E4", "F#4", "G4", "A4", "G4", "F#4", "E4"], "A"
    )
    assert analysis.usage is LineUsage.DORIAN_BORROWING
    assert len(analysis.raised_sevenths) == 0
    assert len(analysis.lowered_sevenths) == 2


def test_classical_line_keeps_convention_and_no_usage():
    """Montée/descente classique : follows_classical_convention, aucun usage."""
    analysis = track_line(CLASSICAL_LINE, "A")
    assert analysis.convention is ConventionState.FOLLOWS
    assert analysis.usage is None
    assert analysis.divergences == ()


def test_no_variable_degrees_line_keeps_state_and_no_usage():
    analysis = track_line(["A3", "B3", "C4", "D4", "E4"], "A")
    assert analysis.convention is ConventionState.NO_VARIABLE_DEGREES
    assert analysis.usage is None


def test_mixed_line_gets_no_named_usage_and_keeps_divergences():
    """Montée mélodique + descente harmonique : mixte, aucun usage nommé."""
    analysis = track_line(
        ["A3", "B3", "C4", "D4", "E4", "F#4", "G#4", "A4", "G#4", "F4", "E4"], "A"
    )
    assert analysis.usage is None
    assert analysis.convention is ConventionState.DIVERGES
    assert analysis.divergences == ("raised_seventh_in_descending_run",)
    assert len(analysis.raised_sixths) == 1
    assert len(analysis.raised_sevenths) == 2
    assert len(analysis.lowered_sixths) == 1


def test_partial_bidirectional_candidate_gets_no_named_usage():
    """7↑ descendante seule (sans 6↑ descendant) : insuffisamment déterminé."""
    analysis = track_line(
        ["A3", "B3", "C4", "D4", "E4", "F#4", "G#4", "A4", "G#4", "G4"], "A"
    )
    assert analysis.usage is None
    assert analysis.convention is ConventionState.DIVERGES
    assert "raised_seventh_in_descending_run" in analysis.divergences


def test_raised_sixth_without_seventh_is_underdetermined_no_usage():
    """Sixte haussée seule : aucun usage nommé, evidence reste ambiguë."""
    analysis = track_line(["A3", "B3", "C4", "D4", "E4", "F#4", "A4"], "A")
    assert analysis.usage is None
    evidence = validate_raised_sixth(analysis)
    assert evidence.state is DistinctivenessState.AMBIGUOUS


def test_both_sevenths_with_raised_sixth_is_mixed_no_usage():
    """Sensible et sous-tonique dans le segment de la 6↑ : aucun usage nommé."""
    analysis = track_line(["A3", "B3", "C4", "E4", "F#4", "G4", "G#4"], "A")
    assert analysis.usage is None
    assert validate_raised_sixth(analysis).state is DistinctivenessState.AMBIGUOUS


def test_usage_exposed_in_summary_beside_convention():
    """Le résumé sérialisable expose usage à côté de convention, pas à sa place."""
    jazz = track_line(JAZZ_LINE, "A").summary()
    assert jazz["usage"] == "bidirectional_jazz_melodic"
    assert jazz["convention"] == "diverges_from_classical_convention"
    assert jazz["divergences"] == [
        "raised_seventh_in_descending_run",
        "raised_sixth_in_descending_run",
    ]

    dorian = track_line(DORIAN_LINE, "A").summary()
    assert dorian["usage"] == "dorian_borrowing"
    assert dorian["convention"] == "diverges_from_classical_convention"

    classical = track_line(CLASSICAL_LINE, "A").summary()
    assert classical["usage"] is None
    assert classical["convention"] == "follows_classical_convention"


def test_line_usage_values_are_stable_labels():
    assert LineUsage.BIDIRECTIONAL_JAZZ_MELODIC.value == "bidirectional_jazz_melodic"
    assert LineUsage.DORIAN_BORROWING.value == "dorian_borrowing"
    assert LineUsage.BIDIRECTIONAL_JAZZ_MELODIC.value != ConventionState.FOLLOWS.value
    assert LineUsage.DORIAN_BORROWING.value != ConventionState.FOLLOWS.value


def test_track_line_bb_is_lowered_second_outside_variable_degrees():
    """Bb en la mineur : étape externe nommée, sans degré de forme."""
    analysis = track_line(["A3", "Bb3", "C4"], "A")
    step = analysis.steps[1]
    assert step.variable is None
    assert step.outside_inflection is not None
    assert step.outside_inflection.name == "lowered_second"
    assert step.outside is step.outside_inflection
    assert step.is_outside
    assert not step.is_variable
    assert all(degree is None for degree in step.degree_in_form.values())
    assert [e.name for e in analysis.outside_events] == ["lowered_second"]
    assert analysis.outside_events[0].position == 1
    assert analysis.variable_events == ()
    assert analysis.convention is ConventionState.NO_VARIABLE_DEGREES


def test_track_line_a_sharp_and_bb_names_differ():
    analysis = track_line(["A#3", "Bb3"], "A")
    names = [s.outside_inflection.name for s in analysis.steps]
    assert names == ["raised_tonic", "lowered_second"]
    assert names[0] != names[1]


def test_track_line_borrowed_third_and_chromatic_fourth():
    analysis = track_line(["A3", "C#4", "D#4"], "A")
    third, fourth = analysis.outside_events
    assert third.name == "raised_third"
    assert third.qualifier == "borrowed_from_major"
    assert third.is_borrowed_from_major
    assert fourth.name == "raised_fourth"
    assert fourth.qualifier == "chromatic"
    assert fourth.is_chromatic
    assert analysis.borrowed_from_major_events == (third,)
    assert analysis.variable_events == ()


def test_track_line_outside_inflections_separate_from_variable_events():
    analysis = track_line(["A3", "Bb3", "C#4", "D#4", "E4", "F#4", "G#4"], "A")
    assert [e.label for e in analysis.variable_events] == ["6", "7"]
    assert [e.name for e in analysis.outside_events] == [
        "lowered_second",
        "raised_third",
        "raised_fourth",
    ]
    assert [e.position for e in analysis.outside_events] == [1, 2, 3]
    # Les segments exposent aussi les deux familles séparément.
    assert analysis.segments[1].outside_events == analysis.outside_events
    assert [e.label for e in analysis.segments[1].variable_events] == ["6", "7"]


def test_follow_outside_inflections_excludes_variable_degrees():
    notes = ["A3", "Bb3", "F#4", "G4"]
    assert [e.name for e in follow_outside_inflections(notes, "A")] == ["lowered_second"]
    assert follow_chromatic_inflections(notes, "A") == follow_outside_inflections(notes, "A")
    assert [e.label for e in follow_variable_degrees(notes, "A")] == ["6", "b7"]


def test_outside_inflections_in_serialisable_summary():
    analysis = track_line(["A3", "Bb3", "C#4", "D#4", "F#4"], "A")
    summary = analysis.summary()
    json.dumps(summary)  # sérialisable sans erreur
    assert summary["outside_inflection_count"] == 3
    assert summary["chromatic_inflection_count"] == 3
    assert summary["borrowed_from_major_count"] == 1
    assert summary["variable_event_count"] == 1
    outside = summary["outside_inflections"]
    assert [entry["name"] for entry in outside] == [
        "lowered_second",
        "raised_third",
        "raised_fourth",
    ]
    assert [entry["pitch"] for entry in outside] == ["Bb", "C#", "D#"]
    assert [entry["position"] for entry in outside] == [1, 2, 3]
    assert outside[1]["qualifier"] == "borrowed_from_major"
    assert outside[2]["qualifier"] == "chromatic"
    assert summary["chromatic_inflections"] == outside


def test_variable_intervals_8_to_11_keep_their_classification_in_lines():
    """Intervalles 8-11 : événements variables inchangés, jamais externes."""
    analysis = track_line(["A3", "F3", "F#3", "G3", "G#3"], "A")
    assert [e.label for e in analysis.variable_events] == ["b6", "6", "b7", "7"]
    assert analysis.outside_events == ()
    assert all(s.outside_inflection is None for s in analysis.steps)
    summary = analysis.summary()
    assert summary["outside_inflection_count"] == 0
    assert summary["outside_inflections"] == []
    assert summary["raised_sixth_count"] == 1
    assert summary["lowered_sixth_count"] == 1
    assert summary["raised_seventh_count"] == 1
    assert summary["lowered_seventh_count"] == 1


# --- Résolution de sensible observée : G# -> A, sans analyse d'accords ---


def test_raised_seventh_immediately_followed_by_tonic_is_leading_tone_resolution():
    """G#4 immédiatement suivi de A4 en la mineur : résolution observable."""
    analysis = track_line(["A3", "B3", "C4", "D4", "E4", "F#4", "G#4", "A4"], "A")
    assert len(analysis.raised_sevenths) == 1
    assert analysis.leading_tone_resolution is True
    assert [s.index for s in analysis.leading_tone_resolutions] == [6]
    assert analysis.steps[6].is_raised_seventh
    assert analysis.steps[6].leading_tone_resolution is True
    assert analysis.steps[6].is_leading_tone_resolution is True
    assert analysis.steps[7].leading_tone_resolution is False
    assert analysis.steps[7].is_leading_tone_resolution is False
    assert all(not s.leading_tone_resolution for s in analysis.steps[:6])
    summary = analysis.summary()
    assert summary["leading_tone_resolution_count"] == 1
    assert summary["leading_tone_resolution_positions"] == [6]
    assert summary["leading_tone_resolutions"] == ["leading_tone_resolution"]
    json.dumps(summary)


def test_raised_seventh_not_immediately_followed_by_tonic_affirms_no_resolution():
    """G# non suivi immédiatement de A : aucune résolution affirmée."""
    # G# suivi de F# (descendant) puis fin : pas de tonique après la sensible.
    analysis = track_line(["A3", "B3", "C4", "D4", "E4", "F#4", "G#4", "F#4"], "A")
    assert len(analysis.raised_sevenths) == 1
    assert analysis.leading_tone_resolution is False
    assert analysis.leading_tone_resolutions == ()
    summary = analysis.summary()
    assert summary["leading_tone_resolution_count"] == 0
    assert summary["leading_tone_resolution_positions"] == []
    assert summary["leading_tone_resolutions"] == []
    # Sensible en dernière position : rien après, rien affirmé.
    tail = track_line(["A3", "B3", "C4", "D4", "E4", "F#4", "G#4"], "A")
    assert tail.leading_tone_resolution is False
    # Tonique plus loin mais non immédiate : pas de résolution.
    delayed = track_line(["A3", "G#4", "F#4", "A4"], "A")
    assert delayed.leading_tone_resolution is False
    assert delayed.leading_tone_resolutions == ()


def test_leading_tone_resolution_only_for_raised_seventh_not_raised_sixth():
    """F# immédiatement suivi de A n'est pas une résolution de sensible."""
    analysis = track_line(["A3", "F#4", "A4"], "A")
    assert analysis.steps[1].is_raised_sixth
    assert analysis.leading_tone_resolution is False
    assert analysis.leading_tone_resolutions == ()
    # Sous-tonique G suivie de A : intervalle 10, jamais une sensible haussée.
    sub = track_line(["A3", "G4", "A4"], "A")
    assert sub.leading_tone_resolution is False


def test_leading_tone_resolution_without_octave_uses_tonic_interval_only():
    """Sans octave : G# -> A est observé par intervalle 0 de la tonique."""
    analysis = track_line(["A", "G#", "A"], "A")
    assert analysis.leading_tone_resolution is True
    assert [s.index for s in analysis.leading_tone_resolutions] == [1]
    no = track_line(["A", "G#", "B"], "A")
    assert no.leading_tone_resolution is False


def test_leading_tone_resolution_in_c_minor_and_descending_harmonic_line():
    """Do mineur : B -> C ; mineur harmonique descendant : G#->F sans tonique."""
    c_minor = track_line(["C4", "D4", "Eb4", "F4", "G4", "A4", "B4", "C5"], "C")
    assert c_minor.leading_tone_resolution is True
    assert [s.index for s in c_minor.leading_tone_resolutions] == [6]
    # Descente avec G#4 suivi de F4 : pas de résolution immédiate, divergence inchangée.
    desc = track_line(["A4", "G#4", "F4", "E4", "D4", "C4", "B3", "A3"], "A")
    assert desc.convention is ConventionState.DIVERGES
    assert desc.leading_tone_resolution is False
    assert "raised_seventh_in_descending_run" in desc.divergences


def test_leading_tone_resolution_repeated_and_only_counted_immediately():
    """Deux G#->A dans la ligne : deux résolutions, pas une de plus."""
    analysis = track_line(["A3", "G#4", "A4", "G#4", "A4"], "A")
    assert [s.index for s in analysis.leading_tone_resolutions] == [1, 3]
    assert analysis.summary()["leading_tone_resolution_count"] == 2
    assert analysis.summary()["leading_tone_resolutions"] == [
        "leading_tone_resolution",
        "leading_tone_resolution",
    ]
