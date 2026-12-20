"""Validation du VI haussé distinctif et explications concurrentes."""

import pytest

from anamu.minor.collections import Inflection, MinorForm, Pitch
from anamu.minor.evidence import (
    CompetingExplanation,
    DistinctivenessState,
    minor_evidence_labels,
    validate_raised_sixth,
    variable_degree_report,
)
from anamu.minor.lines import track_line


def test_distinctive_melodic_minor_raised_sixth():
    """A B C D E F# G# — sixte haussée + sensible + b3 = distinctif."""
    evidence = validate_raised_sixth(
        ["A3", "B3", "C4", "D4", "E4", "F#4", "G#4", "A4"], "A"
    )
    assert evidence.state is DistinctivenessState.DISTINCTIVE_MELODIC_MINOR
    assert evidence.is_distinctive
    assert len(evidence.occurrences) == 1
    assert evidence.occurrences[0].pitch == Pitch("F", 1)
    assert "lowered_third_observed" in evidence.minor_evidence
    assert CompetingExplanation.MELODIC_MINOR_ASC in evidence.competing_explanations
    assert CompetingExplanation.DORIEN not in evidence.competing_explanations
    assert CompetingExplanation.MAJOR_DEGREE_SIXTH not in evidence.competing_explanations
    assert "raised_seventh_co_occurs_rules_out_dorian" in evidence.reasons
    assert evidence.raised_seventh_count == 1
    assert len(evidence.in_ascending_runs) == 1


def test_raised_sixth_with_lowered_seventh_is_dorian_compatible():
    """A B C D E F# G — sixte haussée + sous-tonique + b3 = dorien, pas distinctif."""
    evidence = validate_raised_sixth(
        ["A3", "B3", "C4", "D4", "E4", "F#4", "G4", "A4"], "A"
    )
    assert evidence.state is DistinctivenessState.COMPATIBLE_DORIEN
    assert not evidence.is_distinctive
    assert CompetingExplanation.DORIEN in evidence.competing_explanations
    assert CompetingExplanation.MELODIC_MINOR_ASC not in evidence.competing_explanations
    assert "lowered_seventh_co_occurs_dorian_compatible" in evidence.reasons


def test_raised_sixth_without_minor_evidence_is_major_degree_sixth():
    """A B C# D E F# G# — pas de b3 : la sixte est le degré 6 du majeur."""
    evidence = validate_raised_sixth(
        ["A3", "B3", "C#4", "D4", "E4", "F#4", "G#4", "A4"], "A"
    )
    assert evidence.state is DistinctivenessState.COMPATIBLE_MAJOR
    assert not evidence.is_distinctive
    assert CompetingExplanation.MAJOR_DEGREE_SIXTH in evidence.competing_explanations
    assert "no_minor_evidence_major_degree_sixth_still_open" in evidence.reasons


def test_raised_sixth_without_seventh_is_ambiguous():
    """Sixte haussée et b3, mais septième non observée : dorien et mélodique ouverts."""
    evidence = validate_raised_sixth(["A3", "B3", "C4", "E4", "F#4"], "A")
    assert evidence.state is DistinctivenessState.AMBIGUOUS
    assert not evidence.is_distinctive
    assert CompetingExplanation.SEVENTH_NOT_OBSERVED in evidence.competing_explanations
    assert CompetingExplanation.MELODIC_MINOR_ASC in evidence.competing_explanations
    assert CompetingExplanation.DORIEN in evidence.competing_explanations
    assert "seventh_not_in_context" in evidence.reasons
    assert "seventh_context_mixed_or_missing_explanations_kept" in evidence.reasons


def test_raised_sixth_not_observed():
    evidence = validate_raised_sixth(["A3", "B3", "C4", "D4", "E4"], "A")
    assert evidence.state is DistinctivenessState.NOT_OBSERVED
    assert evidence.occurrences == ()
    assert evidence.competing_explanations == ()
    assert "raised_sixth_not_observed" in evidence.reasons


def test_classical_melodic_line_validates_ascending_context():
    """Montée F#+G# puis descente G+F : la sixte haussée est validée par sa montée.

    Les septièmes des autres segments ne contaminent pas le contexte de la
    sixte haussée : la descente (sous-tonique) est hors segment de la montée.
    """
    evidence = validate_raised_sixth(
        ["A3", "B3", "C4", "D4", "E4", "F#4", "G#4", "A4", "G4", "F4"], "A"
    )
    assert evidence.state is DistinctivenessState.DISTINCTIVE_MELODIC_MINOR
    assert evidence.is_distinctive
    assert "raised_seventh_in_context" in evidence.reasons
    assert "raised_seventh_co_occurs_rules_out_dorian" in evidence.reasons


def test_both_sevenths_in_same_segment_is_ambiguous():
    """Sensible et sous-tonique dans le même segment : ambigu, pas de tranchée."""
    evidence = validate_raised_sixth(
        ["A3", "B3", "C4", "E4", "F#4", "G4", "G#4"], "A"
    )
    assert evidence.state is DistinctivenessState.AMBIGUOUS
    assert not evidence.is_distinctive
    assert "both_sevenths_in_context" in evidence.reasons


def test_minor_evidence_labels():
    analysis = track_line(["A3", "B3", "C4", "D4"], "A")
    assert minor_evidence_labels(analysis) == ("lowered_third_observed",)
    major_ish = track_line(["A3", "B3", "C#4", "D4"], "A")
    assert minor_evidence_labels(major_ish) == ()


def test_validate_accepts_line_analysis():
    analysis = track_line(["A3", "B3", "C4", "D4", "E4", "F#4", "G#4", "A4"], "A")
    evidence = validate_raised_sixth(analysis)
    assert evidence.tonic == Pitch("A", 0)
    assert evidence.is_distinctive


def test_validate_requires_tonic_for_raw_notes():
    with pytest.raises(ValueError):
        validate_raised_sixth(["A3", "B3", "C4"])


def test_variable_degree_report_combines_tracking_and_evidence():
    report = variable_degree_report(
        ["A3", "B3", "C4", "D4", "E4", "F#4", "G#4", "A4"], "A"
    )
    assert report.variable_event_count == 2
    assert report.raised_sixth.is_distinctive
    assert report.forms_whole_line == (MinorForm.MELODIC_ASC,)
    summary = report.summary()
    assert summary["raised_sixth_evidence"]["state"] == "distinctive_melodic_minor"
    assert summary["is_classical_melodic"] is True


def test_evidence_summary_serialisable():
    evidence = validate_raised_sixth(
        ["A3", "B3", "C4", "D4", "E4", "F#4", "G#4", "A4"], "A"
    )
    summary = evidence.summary()
    assert summary["tonic"] == "A"
    assert summary["raised_sixth_count"] == 1
    assert summary["is_distinctive"] is True
    assert summary["state"] == "distinctive_melodic_minor"
    assert "lowered_third_observed" in summary["minor_evidence"]


def test_raised_sixth_in_descending_run_still_reported():
    """La sixte haussée en descente est observée ; le contexte est nommé."""
    evidence = validate_raised_sixth(
        ["A4", "G#4", "F#4", "E4", "D4", "C4", "B3", "A3"], "A"
    )
    assert evidence.state is DistinctivenessState.DISTINCTIVE_MELODIC_MINOR
    assert evidence.in_ascending_runs == ()
    assert len(evidence.occurrences) == 1


# --- Résolution de sensible : raison supplémentaire seulement, verdicts inchangés ---


def test_leading_tone_resolution_reason_added_without_changing_verdict():
    """G#->A en contexte mélodique : raison ajoutée, état et concurrentes inchangés."""
    with_resolution = validate_raised_sixth(
        ["A3", "B3", "C4", "D4", "E4", "F#4", "G#4", "A4"], "A"
    )
    assert with_resolution.state is DistinctivenessState.DISTINCTIVE_MELODIC_MINOR
    assert "leading_tone_resolution" in with_resolution.reasons
    assert with_resolution.has_leading_tone_resolution is True
    assert "raised_seventh_co_occurs_rules_out_dorian" in with_resolution.reasons
    assert CompetingExplanation.MELODIC_MINOR_ASC in with_resolution.competing_explanations
    assert CompetingExplanation.DORIEN not in with_resolution.competing_explanations
    summary = with_resolution.summary()
    assert summary["leading_tone_resolution"] is True
    assert summary["leading_tone_resolution_count"] == 1
    assert summary["state"] == "distinctive_melodic_minor"


def test_no_leading_tone_resolution_reason_or_claim_when_not_observed():
    """Sans chute immédiate sur la tonique : aucune résolution affirmée, verdicts inchangés."""
    # Sensible en dernière position (jamais suivie de A) : distinctif inchangé,
    # raison absente.
    tail = validate_raised_sixth(
        ["A3", "B3", "C4", "D4", "E4", "F#4", "G#4"], "A"
    )
    assert tail.state is DistinctivenessState.DISTINCTIVE_MELODIC_MINOR
    assert "leading_tone_resolution" not in tail.reasons
    assert tail.has_leading_tone_resolution is False
    assert tail.summary()["leading_tone_resolution"] is False
    # Sixte haussée en descente : sensible observée mais jamais suivie de A.
    desc = validate_raised_sixth(["A4", "G#4", "F#4", "E4", "D4", "C4", "B3", "A3"], "A")
    assert desc.state is DistinctivenessState.DISTINCTIVE_MELODIC_MINOR
    assert "leading_tone_resolution" not in desc.reasons
    assert desc.summary()["leading_tone_resolution_count"] == 0


def test_dorian_and_ambiguous_raised_sixth_verdicts_unchanged_without_resolution():
    """Les verdicts existants du VI haussé restent inchangés sans résolution observée."""
    dorian = validate_raised_sixth(
        ["A3", "B3", "C4", "D4", "E4", "F#4", "G4", "A4"], "A"
    )
    assert dorian.state is DistinctivenessState.COMPATIBLE_DORIEN
    assert "leading_tone_resolution" not in dorian.reasons
    assert "lowered_seventh_co_occurs_dorian_compatible" in dorian.reasons
    assert CompetingExplanation.DORIEN in dorian.competing_explanations

    ambiguous = validate_raised_sixth(["A3", "B3", "C4", "E4", "F#4"], "A")
    assert ambiguous.state is DistinctivenessState.AMBIGUOUS
    assert "leading_tone_resolution" not in ambiguous.reasons
    assert "seventh_not_in_context" in ambiguous.reasons
    assert "seventh_context_mixed_or_missing_explanations_kept" in ambiguous.reasons

    major = validate_raised_sixth(
        ["A3", "B3", "C#4", "D4", "E4", "F#4", "G#4", "A4"], "A"
    )
    assert major.state is DistinctivenessState.COMPATIBLE_MAJOR
    assert "no_minor_evidence_major_degree_sixth_still_open" in major.reasons
    # Résolution observée ici : raison supplémentaire seulement, jamais un nouvel état.
    assert "leading_tone_resolution" in major.reasons


def test_leading_tone_resolution_does_not_change_state_when_sixth_not_observed():
    """G#->A sans sixte haussée : état NOT_OBSERVED inchangé, fait toujours exposé."""
    evidence = validate_raised_sixth(["A3", "G#4", "A4"], "A")
    assert evidence.state is DistinctivenessState.NOT_OBSERVED
    assert evidence.occurrences == ()
    assert "raised_sixth_not_observed" in evidence.reasons
    assert "leading_tone_resolution" in evidence.reasons

    no_sixth = validate_raised_sixth(["A3", "G#4", "E4"], "A")
    assert no_sixth.state is DistinctivenessState.NOT_OBSERVED
    assert "leading_tone_resolution" not in no_sixth.reasons


def test_variable_degree_report_exposes_leading_tone_resolution_as_extra_reason():
    """Le rapport combiné expose le fait dans lines et evidence, sans nouvel état."""
    report = variable_degree_report(
        ["A3", "B3", "C4", "D4", "E4", "F#4", "G#4", "A4"], "A"
    )
    assert report.analysis.leading_tone_resolution is True
    assert report.raised_sixth.has_leading_tone_resolution is True
    summary = report.summary()
    assert summary["leading_tone_resolution_count"] == 1
    assert summary["leading_tone_resolutions"] == ["leading_tone_resolution"]
    assert summary["raised_sixth_evidence"]["leading_tone_resolution"] is True
    assert summary["raised_sixth_evidence"]["state"] == "distinctive_melodic_minor"
    assert "leading_tone_resolution" in summary["raised_sixth_evidence"]["reasons"]

    report2 = variable_degree_report(
        ["A3", "B3", "C4", "D4", "E4", "F#4", "G#4"], "A"
    )
    assert report2.analysis.leading_tone_resolution is False
    assert report2.raised_sixth.has_leading_tone_resolution is False
    assert "leading_tone_resolution" not in report2.raised_sixth.reasons
