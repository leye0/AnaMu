"""Pivots, jonctions et confirmations — H06 (modulation, pivots, multi-échelles)."""

import pytest

from anamu.tonal.modulation import (
    ABRUPT_ENTRY,
    ALIGNED,
    APPLIED_DOMINANT,
    CHROMATIC_JUNCTION,
    COMMON_CHORD,
    FormAlignment,
    IMBRICATION,
    INDETERMINATE,
    JUXTAPOSITION,
    NO_DATA,
    PARTIAL,
    PARTIAL_PIVOT,
    SOURCE_ONLY,
    UNDETERMINED_JUNCTION,
    UNMATCHED,
    align_form_boundaries,
    analyze_junction,
    analyze_pivot,
    junction_kind_label,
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


# --------------------------------------------------------------------------- #
# Jonctions entre régions
# --------------------------------------------------------------------------- #


def test_junction_via_am7_pivot_is_imbrication():
    chords = ["C", "F", "Am7", "D7", "G", "D7", "G"]
    junction = analyze_junction(chords, 3, C_MAJOR, G_MAJOR)
    assert junction.kind == IMBRICATION
    assert junction.pivot is not None
    assert junction.pivot.labels == ("vi7", "ii7")
    assert junction.junction_frame == 2
    assert junction.label.startswith("imbrication")
    assert junction.source_name == "C/major" and junction.target_name == "G/major"


def test_junction_via_applied_dominant_is_chromatic():
    chords = ["C", "F", "D7", "G", "D7", "G"]
    junction = analyze_junction(chords, 2, C_MAJOR, G_MAJOR)
    assert junction.kind == CHROMATIC_JUNCTION
    assert junction.pivot is not None
    assert junction.pivot.kind == APPLIED_DOMINANT
    assert junction.pivot.labels == ("V7/V", "V7")
    assert junction.junction_frame == 2
    assert junction_kind_label(junction.kind) == "jonction chromatique"


def test_junction_priority_prefers_common_chord_over_applied_dominant():
    chords = ["C", "F", "Am7", "D7", "G"]
    junction = analyze_junction(chords, 3, C_MAJOR, G_MAJOR)
    assert junction.kind == IMBRICATION
    kinds = {c.kind for c in junction.candidates}
    assert APPLIED_DOMINANT in kinds and COMMON_CHORD in kinds
    assert junction.pivot is not None and junction.pivot.kind == COMMON_CHORD


def test_junction_by_juxtaposition_without_common_chord():
    chords = ["C", "F", "G", "C", "Bb", "Eb", "Bb"]
    junction = analyze_junction(chords, 4, C_MAJOR, B_FLAT_MAJOR)
    assert junction.kind == JUXTAPOSITION
    assert junction.pivot is not None
    assert junction.pivot.kind == ABRUPT_ENTRY
    assert junction.pivot.labels == ("—", "I")


def test_junction_undetermined_when_no_reading():
    chords = ["C", "F", "Bb"]
    junction = analyze_junction(chords, 2, C_MAJOR, G_MAJOR)
    assert junction.kind == UNDETERMINED_JUNCTION
    assert junction.pivot is None
    assert junction.junction_frame is None
    assert junction.evidence


def test_junction_undetermined_without_anchored_center():
    chords = ["C", "F", "G"]
    junction = analyze_junction(chords, 1, None, G_MAJOR)
    assert junction.kind == UNDETERMINED_JUNCTION
    assert "non ancré" in junction.evidence[0]
    assert junction.as_dict()["kind"] == UNDETERMINED_JUNCTION


def test_junction_span_extends_backward_only():
    chords = ["Am7", "D7", "G", "D7", "G"]
    tight = analyze_junction(chords, 2, C_MAJOR, G_MAJOR, span=0)
    assert tight.junction_frame == 2
    assert tight.kind == IMBRICATION
    assert tight.pivot is not None and tight.pivot.labels == ("V", "I")
    wide = analyze_junction(chords, 2, C_MAJOR, G_MAJOR, span=2)
    assert wide.kind == IMBRICATION
    assert wide.pivot is not None and wide.pivot.labels == ("V", "I")
    backward = [c.labels for c in wide.candidates]
    assert ("vi7", "ii7") in backward


def test_junction_rejects_out_of_range_boundary():
    with pytest.raises(ValueError):
        analyze_junction(["C", "G"], 5, C_MAJOR, G_MAJOR)
    with pytest.raises(ValueError):
        analyze_junction(["C", "G"], 1, C_MAJOR, G_MAJOR, span=-1)


def test_junction_records_form_boundary_flag():
    chords = ["C", "F", "Am7", "D7", "G"]
    junction = analyze_junction(chords, 3, C_MAJOR, G_MAJOR, form_boundaries=(3, 7))
    assert junction.at_form_boundary
    other = analyze_junction(chords, 3, C_MAJOR, G_MAJOR, form_boundaries=(2,))
    assert not other.at_form_boundary


# --------------------------------------------------------------------------- #
# Frontières de régions et forme déclarée
# --------------------------------------------------------------------------- #


def test_form_alignment_without_declared_form_is_no_data():
    alignment = align_form_boundaries([3, 7], [])
    assert alignment.status == NO_DATA
    assert alignment.matched == () and alignment.unbacked == ()
    assert alignment.as_dict()["status"] == NO_DATA


def test_form_alignment_exact_match():
    alignment = align_form_boundaries([3, 7], [3, 7])
    assert alignment.status == ALIGNED
    assert alignment.matched == (3, 7)
    assert alignment.unbacked == () and alignment.unmatched_form == ()


def test_form_alignment_keeps_both_kinds_of_gaps():
    alignment = align_form_boundaries([3, 7, 11], [3, 9])
    assert alignment.status == PARTIAL
    assert alignment.matched == (3,)
    assert alignment.unbacked == (7, 11)
    assert alignment.unmatched_form == (9,)
    assert isinstance(alignment, FormAlignment)


def test_form_alignment_unmatched_when_nothing_coincides():
    alignment = align_form_boundaries([4, 8], [3, 9])
    assert alignment.status == UNMATCHED
    assert alignment.matched == ()
