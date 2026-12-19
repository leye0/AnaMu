"""Pivots et lectures doubles — H06 (modulation, pivots, confirmations)."""

import pytest

from anamu.tonal.modulation import (
    ABRUPT_ENTRY,
    APPLIED_DOMINANT,
    COMMON_CHORD,
    INDETERMINATE,
    PARTIAL_PIVOT,
    SOURCE_ONLY,
    analyze_pivot,
    pivot_kind_label,
)

C_MAJOR = (0, "major")
G_MAJOR = (7, "major")
A_MINOR = (9, "natural_minor")
C_MINOR = (0, "natural_minor")
B_FLAT_MAJOR = (10, "major")


def test_double_reading_am7_is_a_common_pivot():
    pivot = analyze_pivot("Am7", C_MAJOR, G_MAJOR)
    assert pivot.kind == COMMON_CHORD
    assert pivot.labels == ("vi7", "ii7")
    assert pivot.observed_in_both
    assert pivot.is_pivot
    assert pivot.source_name == "C/major" and pivot.target_name == "G/major"
    assert pivot.as_dict()["labels"] == ["vi7", "ii7"]


def test_common_chord_keeps_both_degree_labels():
    assert analyze_pivot("C", C_MAJOR, G_MAJOR).labels == ("I", "IV")
    assert analyze_pivot("G", C_MAJOR, G_MAJOR).labels == ("V", "I")
    for symbol in ("C", "G", "Am7"):
        assert analyze_pivot(symbol, C_MAJOR, G_MAJOR).kind == COMMON_CHORD


def test_applied_dominant_is_the_chromatic_junction():
    pivot = analyze_pivot("D7", C_MAJOR, G_MAJOR)
    assert pivot.kind == APPLIED_DOMINANT
    assert pivot.labels == ("V7/V", "V7")
    assert not pivot.observed_in_source
    assert pivot.observed_in_target
    assert not pivot.is_pivot
    assert pivot_kind_label(pivot.kind).startswith("jonction chromatique")


def test_applied_dominant_into_minor_without_exact_quality():
    pivot = analyze_pivot("E7", C_MAJOR, A_MINOR)
    assert pivot.kind == APPLIED_DOMINANT
    assert pivot.target_reading.label in ("V7/i", "V7")
    assert any(r.status == "tonicization_candidate" for r in pivot.source_readings)


def test_partial_pivot_when_quality_diverges():
    pivot = analyze_pivot("C", C_MAJOR, C_MINOR)
    assert pivot.kind == PARTIAL_PIVOT
    assert pivot.observed_in_source
    assert not pivot.observed_in_target
    assert pivot.target_reading.status == "quality_mismatch"
    assert pivot.target_reading.degree == 1
    assert pivot.is_pivot


def test_abrupt_entry_without_source_reading():
    pivot = analyze_pivot("Bb", C_MAJOR, B_FLAT_MAJOR)
    assert pivot.kind == ABRUPT_ENTRY
    assert pivot.labels == ("—", "I")
    assert pivot.observed_in_target
    assert not pivot.observed_in_source
    assert pivot_kind_label(pivot.kind).startswith("juxtaposition")


def test_source_only_is_not_a_pivot():
    pivot = analyze_pivot("F", C_MAJOR, G_MAJOR)
    assert pivot.kind == SOURCE_ONLY
    assert pivot.labels == ("IV", "—")
    assert not pivot.is_pivot


def test_indeterminate_stays_explicit():
    pivot = analyze_pivot("Bb", C_MAJOR, G_MAJOR)
    assert pivot.kind == INDETERMINATE
    assert not pivot.observed_in_source and not pivot.observed_in_target
    assert pivot_kind_label(INDETERMINATE) == "indéterminé"


def test_alternative_readings_remain_visible():
    pivot = analyze_pivot("D7", C_MAJOR, G_MAJOR)
    labels = [r.label for r in pivot.source_readings]
    assert "V7/V" in labels
    assert any(r.status == "quality_mismatch" for r in pivot.source_readings)


def test_pivot_accepts_chord_objects_and_reports_evidence():
    from anamu.tonal.chords import parse_chord

    pivot = analyze_pivot(parse_chord("Am7"), C_MAJOR, G_MAJOR)
    evidence = pivot.evidence
    assert any("vi7" in item for item in evidence)
    assert any("ii7" in item for item in evidence)
    assert pivot.as_dict()["kind"] == COMMON_CHORD


def test_pivot_error_on_unknown_symbol():
    from anamu.tonal.chords import ChordError

    with pytest.raises(ChordError):
        analyze_pivot("Zz9", C_MAJOR, G_MAJOR)
