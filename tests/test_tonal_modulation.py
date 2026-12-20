"""Pivots, jonctions et confirmations — H06 (modulation, pivots, multi-échelles)."""

import pytest

from anamu.tonal.chords import ChordError, parse_chord
from anamu.tonal.context import analyze_chords, analyze_work
from anamu.tonal.modulation import (
    ABRUPT_ENTRY,
    ABSENT,
    ALIGNED,
    APPLIED_DOMINANT,
    CHROMATIC_JUNCTION,
    COMMON_CHORD,
    CONFIRMED,
    EXAMPLE_PROGRESSION,
    IMBRICATION,
    INCONCLUSIVE,
    INDETERMINATE,
    JUXTAPOSITION,
    MODULATIONS_TYPED,
    MULTI_SCALE,
    NO_DATA,
    PARTIAL,
    PARTIAL_PIVOT,
    PARTIALLY_TYPED,
    SCALE_CADENCE,
    SCALE_FRAME,
    SCALE_REGION,
    SCALE_WINDOW,
    SCALE_WORK,
    SINGLE_REGION,
    SINGLE_SCALE,
    SOURCE_ONLY,
    UNDETERMINED_JUNCTION,
    UNMATCHED,
    UNTYPED,
    CenterConfirmation,
    Confirmation,
    FormAlignment,
    align_form_boundaries,
    analyze_junction,
    analyze_modulation,
    analyze_pivot,
    confirm_center,
    example_report,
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
    pivot = analyze_pivot(parse_chord("Am7"), C_MAJOR, G_MAJOR)
    evidence = pivot.evidence
    assert any("vi7" in item for item in evidence)
    assert any("ii7" in item for item in evidence)
    assert pivot.as_dict()["kind"] == COMMON_CHORD


def test_pivot_error_on_unknown_symbol():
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


# --------------------------------------------------------------------------- #
# Confirmations multi-échelles
# --------------------------------------------------------------------------- #

D_FLAT_MAJOR = (1, "major")


def test_frame_confirmation_counts_observed_supports():
    result = confirm_center(["C", "G7", "C", "F"], C_MAJOR)
    frame = result.confirmation(SCALE_FRAME)
    assert frame is not None
    assert frame.status == CONFIRMED
    assert frame.count == 4
    assert any("I" in item for item in frame.evidence)


def test_window_confirmation_sees_repeated_supports():
    chords = ["G", "D7", "G", "D7", "G", "G"]
    result = confirm_center(chords, G_MAJOR, window=3, min_supports=2)
    window = result.confirmation(SCALE_WINDOW)
    assert window is not None
    assert window.status == CONFIRMED
    assert window.count >= 1
    assert any("appuis répétés" in item for item in window.evidence)


def test_repeated_supports_in_g_and_d_flat_historical_case():
    g_part = ["G", "D7", "G", "Em", "D7", "G"]
    db_part = ["Db", "Ab7", "Db", "Gb", "Ab7", "Db"]
    chords = g_part + db_part
    g_result = confirm_center(chords, G_MAJOR, 0, 6, window=3)
    db_result = confirm_center(chords, D_FLAT_MAJOR, 6, 12, window=3)
    assert g_result.confirmation(SCALE_WINDOW).status == CONFIRMED
    assert db_result.confirmation(SCALE_WINDOW).status == CONFIRMED
    assert g_result.confirmed_scales
    assert SCALE_WINDOW in db_result.confirmed_scales


def test_window_partial_when_supports_never_repeat():
    chords = ["C", "F", "Bb", "Am", "F", "Eb"]
    result = confirm_center(chords, G_MAJOR, window=3, min_supports=2)
    window = result.confirmation(SCALE_WINDOW)
    assert window is not None
    assert window.status == PARTIAL
    assert window.status != CONFIRMED


def test_cadence_confirmation_requires_observed_cadence():
    closing = confirm_center(["C", "F", "G7", "C"], C_MAJOR)
    cadence = closing.confirmation(SCALE_CADENCE)
    assert cadence is not None
    assert cadence.status == CONFIRMED
    assert any("clôture" in item for item in cadence.evidence)

    without = confirm_center(["C", "F", "C", "F"], C_MAJOR)
    assert without.confirmation(SCALE_CADENCE).status == ABSENT


def test_region_confirmation_uses_anchored_region():
    chords = ["C", "Am", "F", "G7", "C", "G", "Am", "D7", "G", "G"]
    work = analyze_work(chords, window=3)
    region = next(r for r in work.regions if r.center is not None)
    anchored = confirm_center(chords, region.center, region.start, region.end, region=region)
    assert anchored.confirmation(SCALE_REGION).status == CONFIRMED
    other = confirm_center(chords, D_FLAT_MAJOR, region.start, region.end, region=region)
    assert other.confirmation(SCALE_REGION).status == ABSENT
    missing = confirm_center(chords, region.center, region.start, region.end)
    assert missing.confirmation(SCALE_REGION).status == NO_DATA


def test_region_confirmation_marks_concurrent_center_as_partial():
    chords = ["C", "Am", "F", "G7", "C", "G", "Am", "D7", "G", "G"]
    work = analyze_work(chords, window=3)
    region = next(r for r in work.regions if r.center is not None and r.concurrent)
    concurrent = region.concurrent[0]
    result = confirm_center(chords, concurrent, region.start, region.end, region=region)
    assert result.confirmation(SCALE_REGION).status == PARTIAL


def test_work_confirmation_uses_global_hierarchy():
    chords = ["C", "F", "G7", "C"]
    hierarchy = analyze_chords(chords).centers
    result = confirm_center(chords, C_MAJOR, hierarchy=hierarchy)
    work = result.confirmation(SCALE_WORK)
    assert work is not None
    assert work.status == CONFIRMED
    assert any("hiérarchie" in item for item in work.evidence)
    absent = confirm_center(chords, D_FLAT_MAJOR, hierarchy=hierarchy)
    assert absent.confirmation(SCALE_WORK).status in (ABSENT, PARTIAL)


def test_region_confirmation_inconclusive_when_not_anchored():
    from anamu.tonal.context import Region

    region = Region(start=0, end=3, center=C_MAJOR, status="inconclusive")
    result = confirm_center(["C", "F", "C"], C_MAJOR, 0, 3, region=region)
    item = result.confirmation(SCALE_REGION)
    assert item is not None
    assert isinstance(item, Confirmation)
    assert item.status == INCONCLUSIVE


def test_center_confirmation_is_structured():
    result = confirm_center(["C", "G7", "C"], C_MAJOR, hierarchy=analyze_chords(["C", "G7", "C"]).centers)
    assert isinstance(result, CenterConfirmation)
    assert result.center_name == "C/major"
    assert result.confirmation("unknown") is None
    assert result.confirmation(SCALE_FRAME).scale_label == "trame"


def test_aggregate_status_counts_scales():
    chords = ["C", "F", "G7", "C"]
    hierarchy = analyze_chords(chords).centers
    result = confirm_center(chords, C_MAJOR, hierarchy=hierarchy)
    assert result.status == MULTI_SCALE
    assert result.multi_scale
    assert SCALE_FRAME in result.confirmed_scales
    assert SCALE_CADENCE in result.confirmed_scales
    assert result.missing_scales
    assert result.as_dict()["status"] == MULTI_SCALE


def test_aggregate_single_scale_when_only_frames():
    result = confirm_center(["C"], C_MAJOR, hierarchy=())
    assert result.status == SINGLE_SCALE
    assert result.confirmed_scales == (SCALE_FRAME,)


def test_aggregate_absent_for_foreign_center():
    result = confirm_center(["C", "F", "C"], (6, "major"))
    assert result.status == ABSENT
    assert result.confirmed_scales == ()
    assert result.confirmation(SCALE_FRAME).status == ABSENT


def test_empty_window_is_explicit_no_data():
    result = confirm_center([], C_MAJOR)
    assert result.status == NO_DATA
    assert all(c.status == NO_DATA for c in result.confirmations)
    result2 = confirm_center(["C", "G"], C_MAJOR, start=1, end=1)
    assert result2.status == NO_DATA


def test_window_shorter_than_span_uses_the_slice():
    result = confirm_center(["G", "D7", "G"], G_MAJOR, window=8, min_supports=2)
    assert result.confirmation(SCALE_WINDOW).status == CONFIRMED


def test_confirm_center_validates_arguments():
    with pytest.raises(ValueError):
        confirm_center(["C"], C_MAJOR, window=0)
    with pytest.raises(ValueError):
        confirm_center(["C"], C_MAJOR, min_supports=0)
    with pytest.raises(ValueError):
        confirm_center(["C", "G"], C_MAJOR, start=2, end=1)
    with pytest.raises(ValueError):
        confirm_center(["C", "G"], C_MAJOR, start=0, end=5)


# --------------------------------------------------------------------------- #
# Rapport intégré de modulation
# --------------------------------------------------------------------------- #




def test_example_report_is_typed_with_historical_shapes():
    report = example_report()
    assert report.status == MODULATIONS_TYPED
    assert len(report.junctions) == 3
    kinds = [j.kind for j in report.junctions]
    assert IMBRICATION in kinds
    assert CHROMATIC_JUNCTION in kinds
    assert any(c.labels == ("vi7", "ii7") for c in report.comparisons)
    assert len(report.comparisons) >= 5
    assert "G/major" in report.multi_scale_centers
    assert "Db/major" in report.multi_scale_centers
    assert EXAMPLE_PROGRESSION[4] == "Am7"


def test_example_report_confirms_repeated_supports_in_g_and_d_flat():
    report = example_report()
    by_name = {c.center_name: c for c in report.confirmations}
    g = by_name["G/major"].confirmation(SCALE_WINDOW)
    db = by_name["Db/major"].confirmation(SCALE_WINDOW)
    assert g.status == CONFIRMED and db.status == CONFIRMED
    assert any("appuis répétés" in item for item in g.evidence)
    assert any("appuis répétés" in item for item in db.evidence)


def test_example_report_validates_form_boundaries():
    report = example_report()
    alignment = report.form_alignment
    assert alignment.matched
    assert alignment.unbacked or alignment.unmatched_form
    assert alignment.status in (PARTIAL, ALIGNED, UNMATCHED)
    typed_at_form = [j for j in report.junctions if j.at_form_boundary]
    assert typed_at_form


def test_report_rendering_is_deterministic():
    report = example_report()
    lines = report.lines()
    assert lines[0].startswith("modulation —")
    assert any("imbrication" in line for line in lines)
    assert any("confirmation" in line for line in lines)
    assert any(line.startswith("forme") for line in lines)
    assert report.lines() == lines
    assert "comparaison(s) de centres" in report.summary()
    payload = report.as_dict()
    assert payload["status"] == report.status
    assert len(payload["junctions"]) == 3


def test_analyze_modulation_empty_and_single_region():
    empty = analyze_modulation([])
    assert empty.status == NO_DATA
    assert empty.summary() == "aucune donnée"
    assert empty.junctions == () and empty.confirmations == ()
    single = analyze_modulation(["C", "F", "G7", "C"])
    assert single.status == SINGLE_REGION
    assert single.junctions == ()
    assert single.confirmations


def test_analyze_modulation_reports_undetermined_junctions():
    report = analyze_modulation(["C", "F", "Bb", "C", "F", "Bb"], window=2)
    assert report.status in (MODULATIONS_TYPED, PARTIALLY_TYPED, UNTYPED, SINGLE_REGION)
    assert report.typed_junctions or report.undetermined_junctions or report.status == SINGLE_REGION
    assert isinstance(report.as_dict()["form_alignment"], dict)
