"""Suivi des degrés variables dans les lignes ascendantes et descendantes."""

import pytest

from anamu.minor.collections import Inflection, MinorError, MinorForm, Pitch
from anamu.minor.lines import (
    ConventionState,
    Direction,
    LineNote,
    follow_variable_degrees,
    parse_line_note,
    track_line,
)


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
