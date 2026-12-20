"""Pivots, jonctions et confirmations — H06 (modulation, pivots, multi-échelles).

Cas enharmonique (coordination H12, sans production H12) : do mineur → ré♭
majeur avec ``Ab7`` à la frontière et appuis répétés en ré♭. La réécriture
exacte ``Gb→F#`` (mêmes classes de hauteurs, graphie différente) est visible
en preuve, à côté de la lecture dominante appliquée (``V7`` en ré♭), sans
pivot diatonique fabriqué et sans aucune catégorie de sixte augmentée
(périmètre H12).
"""

import pytest

from anamu.tonal.chords import ChordError, parse_chord
from anamu.tonal.context import analyze_chords, analyze_work
from anamu.tonal.modulation import (
    ABRUPT_ENTRY,
    ABSENT,
    ALIGNED,
    APPLIED_DOMINANT,
    ARBITRATED,
    CHROMATIC_JUNCTION,
    COMMON_CHORD,
    CONFIRMED,
    ENHARMONIC_JUNCTION,
    _JUNCTION_LABELS,
    _KIND_LABELS,
    EPISTEMIC_STATUS,
    EXAMPLE_PROGRESSION,
    HISTORICAL_CERTIFICATION,
    IMBRICATION,
    INCONCLUSIVE,
    INDETERMINATE,
    JUNCTION_TYPE_EPISTEMIC_STATUSES,
    JUXTAPOSITION,
    MODULATIONS_TYPED,
    MULTI_SCALE,
    NO_DATA,
    NOT_ARBITRATED,
    PARTIAL,
    PARTIAL_PIVOT,
    PARTIALLY_TYPED,
    PERCEPTUAL_TYPING,
    PIVOT_TYPE_EPISTEMIC_STATUSES,
    SCALE_CADENCE,
    SCALE_FRAME,
    SCALE_REGION,
    SCALE_WINDOW,
    SCALE_WORK,
    SINGLE_REGION,
    SINGLE_SCALE,
    SOURCE_ONLY,
    THREE_JUNCTION_TYPES,
    THREE_TYPE_EPISTEMIC_STATUS,
    UNDETERMINED_JUNCTION,
    UNMATCHED,
    UNTYPED,
    CenterConfirmation,
    CenterFrameReading,
    CenterReading,
    Confirmation,
    FormAlignment,
    MultiPivotReading,
    align_form_boundaries,
    analyze_junction,
    analyze_modulation,
    analyze_pivot,
    analyze_pivot_multi,
    arbitration_label,
    confirm_center,
    example_report,
    junction_kind_label,
    junction_type_contract,
    junction_type_epistemic_status,
    pivot_kind_label,
    pivot_type_epistemic_status,
)

C_MAJOR = (0, "major")
G_MAJOR = (7, "major")
A_MINOR = (9, "natural_minor")
C_MINOR = (0, "natural_minor")
B_FLAT_MAJOR = (10, "major")
D_MAJOR = (2, "major")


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


# --------------------------------------------------------------------------- #
# Lectures doubles et imbrication à plus de deux centres (N > 2)
# --------------------------------------------------------------------------- #


def test_multi_pivot_three_centers_shows_observations_and_readings():
    multi = analyze_pivot_multi("Am7", (C_MAJOR, G_MAJOR, A_MINOR))
    assert isinstance(multi, MultiPivotReading)
    assert multi.kind == COMMON_CHORD
    assert multi.labels == ("vi7", "ii7", "i7")
    assert multi.observed_in == ("C/major", "G/major", "A/natural_minor")
    assert multi.n_centers == 3
    assert multi.is_pivot
    assert multi.arbitration == ARBITRATED
    payload = multi.as_dict()
    assert payload["observed_in"] == ["C/major", "G/major", "A/natural_minor"]
    assert [c["label"] for c in payload["centers"]] == ["vi7", "ii7", "i7"]
    assert all(c["observed"] for c in payload["centers"])


def test_multi_pivot_preserves_pairwise_comparisons():
    multi = analyze_pivot_multi("Am7", (C_MAJOR, G_MAJOR, A_MINOR))
    assert len(multi.pairwise) == 3
    pair = analyze_pivot("Am7", C_MAJOR, G_MAJOR)
    assert pair.labels == ("vi7", "ii7")
    kept = [
        p
        for p in multi.pairwise
        if (p.source_center, p.target_center) == (C_MAJOR, G_MAJOR)
    ]
    assert len(kept) == 1
    assert kept[0].kind == pair.kind and kept[0].labels == pair.labels
    assert any(p.labels == ("vi7", "ii7") for p in multi.pairwise)
    assert multi.pairwise[0].as_dict() == pair.as_dict()


def test_multi_pivot_two_centers_exactly_matches_pairwise_kind():
    cases = (
        ("Am7", C_MAJOR, G_MAJOR, COMMON_CHORD),
        ("D7", C_MAJOR, G_MAJOR, APPLIED_DOMINANT),
        ("F", C_MAJOR, G_MAJOR, SOURCE_ONLY),
        ("Bb", C_MAJOR, G_MAJOR, INDETERMINATE),
        ("Bb", C_MAJOR, B_FLAT_MAJOR, ABRUPT_ENTRY),
        ("C", C_MAJOR, C_MINOR, PARTIAL_PIVOT),
    )
    for symbol, source, target, expected in cases:
        pair = analyze_pivot(symbol, source, target)
        multi = analyze_pivot_multi(symbol, (source, target))
        assert pair.kind == expected
        assert multi.kind == pair.kind
        assert multi.labels == pair.labels
        assert multi.arbitration is None
        assert len(multi.pairwise) == 1
        assert multi.pairwise[0].as_dict() == pair.as_dict()


def test_multi_pivot_via_analyze_pivot_extra_centers():
    pair = analyze_pivot("Am7", C_MAJOR, G_MAJOR)
    assert isinstance(pair, MultiPivotReading) is False
    multi = analyze_pivot("Am7", C_MAJOR, G_MAJOR, A_MINOR)
    assert isinstance(multi, MultiPivotReading)
    assert multi.kind == COMMON_CHORD
    assert multi.observed_in == ("C/major", "G/major", "A/natural_minor")


def test_multi_pivot_non_arbitrated_when_centers_compete():
    multi = analyze_pivot_multi("D7", (C_MAJOR, G_MAJOR, D_MAJOR))
    assert multi.kind == INDETERMINATE
    assert multi.arbitration == NOT_ARBITRATED
    assert multi.observed_in == ("G/major",)
    kinds = {p.kind for p in multi.pairwise}
    assert APPLIED_DOMINANT in kinds and PARTIAL_PIVOT in kinds
    assert len(multi.pairwise) == 3
    assert "non départagé" in arbitration_label(NOT_ARBITRATED)
    assert multi.as_dict()["arbitration"] == NOT_ARBITRATED
    assert any("pairwise" in item for item in multi.evidence)


def test_multi_pivot_keeps_source_only_when_rivals_are_neutral():
    # F n'appartient qu'à do : les paires sans lecture exploitable ne
    # concurrencent pas et ne fabriquent pas un verdict indéterminé.
    multi = analyze_pivot_multi("F", (C_MAJOR, G_MAJOR, D_MAJOR))
    assert multi.kind == SOURCE_ONLY
    assert multi.arbitration == ARBITRATED
    assert multi.observed_in == ("C/major",)


def test_multi_pivot_requires_at_least_two_centers():
    with pytest.raises(ValueError):
        analyze_pivot_multi("Am7", (C_MAJOR,))


def test_junction_three_centers_lists_candidates_per_center():
    chords = ["C", "F", "Am7", "D7", "G", "D7", "G"]
    junction = analyze_junction(
        chords, 3, C_MAJOR, G_MAJOR, span=4, extra_centers=(A_MINOR,)
    )
    assert junction.kind == IMBRICATION
    assert junction.arbitration == ARBITRATED
    assert junction.pivot is not None and junction.pivot.labels == ("vi7", "ii7")
    assert junction.extra_centers == (A_MINOR,)
    assert junction.concerned_centers == ("C/major", "G/major", "A/natural_minor")
    by_center = dict(junction.candidates_by_center)
    assert set(by_center) == {"C/major", "G/major", "A/natural_minor"}
    assert all(items for items in by_center.values())
    assert all(
        isinstance(item, CenterFrameReading) for items in by_center.values() for item in items
    )
    payload = junction.as_dict()
    assert payload["arbitration"] == ARBITRATED
    assert "concordance" in payload["arbitration_label"]
    assert len(payload["center_candidates"]) == sum(len(v) for v in by_center.values())
    assert any(c.labels == ("vi7", "ii7") for c in junction.candidates)


def test_junction_three_centers_non_arbitrated_when_priority_insufficient():
    # D7 en zone : chromatique vers sol pour la paire do/sol, pivot partiel
    # sol/ré pour la paire sol/ré — concurrence non départagée.
    junction = analyze_junction(
        ["C", "D7", "G"], 1, C_MAJOR, G_MAJOR, span=0, extra_centers=(D_MAJOR,)
    )
    assert junction.kind == UNDETERMINED_JUNCTION
    assert junction.arbitration == NOT_ARBITRATED
    assert junction.pivot is None and junction.junction_frame is None
    assert any("concurrence non départagée" in item for item in junction.evidence)
    assert any("jonction chromatique" in item for item in junction.evidence)
    assert any("imbrication" in item for item in junction.evidence)
    by_center = dict(junction.candidates_by_center)
    assert set(by_center) == {"C/major", "G/major", "D/major"}
    assert any(item.observed for item in by_center["G/major"])
    payload = junction.as_dict()
    assert payload["kind"] == UNDETERMINED_JUNCTION
    assert payload["arbitration"] == NOT_ARBITRATED
    assert "non départagé" in payload["arbitration_label"]


def test_junction_multi_without_any_reading_stays_undetermined():
    junction = analyze_junction(
        ["C", "F", "Bb"], 2, C_MAJOR, G_MAJOR, span=0, extra_centers=(D_MAJOR,)
    )
    assert junction.kind == UNDETERMINED_JUNCTION
    assert junction.arbitration is None
    assert "aucune lecture double" in junction.evidence[0]
    assert junction.center_candidates
    assert dict(junction.candidates_by_center).keys() == {
        "C/major",
        "G/major",
        "D/major",
    }


def test_junction_two_centers_unaffected_by_extension():
    chords = ["C", "F", "Am7", "D7", "G"]
    plain = analyze_junction(chords, 3, C_MAJOR, G_MAJOR)
    empty = analyze_junction(chords, 3, C_MAJOR, G_MAJOR, extra_centers=())
    assert empty.as_dict() == plain.as_dict()
    assert plain.kind == IMBRICATION
    assert plain.pivot is not None and plain.pivot.labels == ("vi7", "ii7")
    assert plain.arbitration is None
    assert plain.extra_centers == () and plain.center_candidates == ()


def test_two_center_cases_keep_statuses_and_labels():
    pivot = analyze_pivot("Am7", C_MAJOR, G_MAJOR)
    assert pivot.kind == COMMON_CHORD and pivot.labels == ("vi7", "ii7")
    assert pivot_kind_label(pivot.kind) == "pivot commun (imbrication)"
    imbrication = analyze_junction(
        ["C", "F", "Am7", "D7", "G", "D7", "G"], 3, C_MAJOR, G_MAJOR
    )
    assert imbrication.kind == IMBRICATION
    assert imbrication.label == "imbrication (pivot commun)"
    chromatic = analyze_junction(["C", "F", "D7", "G", "D7", "G"], 2, C_MAJOR, G_MAJOR)
    assert chromatic.kind == CHROMATIC_JUNCTION
    assert chromatic.label == "jonction chromatique"
    juxtaposition = analyze_junction(
        ["C", "F", "G", "C", "Bb", "Eb", "Bb"], 4, C_MAJOR, B_FLAT_MAJOR
    )
    assert juxtaposition.kind == JUXTAPOSITION
    assert juxtaposition.label == "juxtaposition"


def test_example_report_two_center_statuses_and_labels_unchanged():
    report = example_report()
    kinds = [j.kind for j in report.junctions]
    labels = [j.label for j in report.junctions]
    assert kinds == [IMBRICATION, CHROMATIC_JUNCTION, IMBRICATION]
    assert labels == [
        "imbrication (pivot commun)",
        "jonction chromatique",
        "imbrication (pivot commun)",
    ]
    assert any(c.labels == ("vi7", "ii7") for c in report.comparisons)
    assert report.status == MODULATIONS_TYPED
    for junction in report.junctions:
        assert junction.extra_centers == ()
        assert junction.center_candidates == ()
        assert junction.arbitration is None


def test_added_types_carry_explicit_epistemic_status():
    assert EPISTEMIC_STATUS == "vocabulaire historique, non certifié"
    assert "non certifié" in EPISTEMIC_STATUS
    multi = analyze_pivot_multi("Am7", (C_MAJOR, G_MAJOR, A_MINOR))
    assert multi.epistemic_status == EPISTEMIC_STATUS
    assert multi.as_dict()["epistemic_status"] == EPISTEMIC_STATUS
    center = multi.centers[0]
    assert isinstance(center, CenterReading)
    assert center.epistemic_status == EPISTEMIC_STATUS
    assert center.as_dict()["epistemic_status"] == EPISTEMIC_STATUS
    junction = analyze_junction(
        ["C", "D7", "G"], 1, C_MAJOR, G_MAJOR, span=0, extra_centers=(D_MAJOR,)
    )
    payload = junction.as_dict()
    assert payload["epistemic_status"] == THREE_TYPE_EPISTEMIC_STATUS
    assert junction.epistemic_status == THREE_TYPE_EPISTEMIC_STATUS
    assert isinstance(junction.center_candidates[0], CenterFrameReading)
    assert junction.center_candidates[0].epistemic_status == EPISTEMIC_STATUS
    for item in payload["center_candidates"]:
        assert item["epistemic_status"] == EPISTEMIC_STATUS
    assert "vocabulaire historique, non certifié" in arbitration_label(ARBITRATED)
    assert "vocabulaire historique, non certifié" in arbitration_label(NOT_ARBITRATED)
    assert "non certifié" in arbitration_label(NOT_ARBITRATED)


# --------------------------------------------------------------------------- #
# Statut non certifié des trois types et contrat pour H35
# --------------------------------------------------------------------------- #


def test_three_type_epistemic_status_is_explicit_and_uncertified():
    status = THREE_TYPE_EPISTEMIC_STATUS
    assert "vocabulaire historique" in status
    assert "imbrication" in status
    assert "jonction chromatique" in status
    assert "juxtaposition" in status
    assert "rapports datés" in status
    assert "modèle Beaudet" in status
    assert "certification historique : non établie" in status
    assert "typage perceptif : non évalué" in status
    assert HISTORICAL_CERTIFICATION == "non établie"
    assert PERCEPTUAL_TYPING == "non évalué"
    # Aucune affirmation contraire : ni certification établie, ni typage évalué.
    assert "certification historique : établie" not in status
    assert "typage perceptif : évalué" not in status.replace("non évalué", "")


def test_every_defined_pivot_and_junction_type_carries_the_status():
    assert set(PIVOT_TYPE_EPISTEMIC_STATUSES) == {
        COMMON_CHORD,
        PARTIAL_PIVOT,
        APPLIED_DOMINANT,
        ABRUPT_ENTRY,
        SOURCE_ONLY,
        INDETERMINATE,
    }
    assert set(PIVOT_TYPE_EPISTEMIC_STATUSES) == set(_KIND_LABELS)
    # Tout type de jonction défini (y compris ENHARMONIC_JUNCTION) est couvert :
    # le jeu attendu est dérivé de _JUNCTION_LABELS, source des types définis.
    assert set(JUNCTION_TYPE_EPISTEMIC_STATUSES) == set(_JUNCTION_LABELS)
    assert ENHARMONIC_JUNCTION in JUNCTION_TYPE_EPISTEMIC_STATUSES
    assert (
        junction_type_epistemic_status(ENHARMONIC_JUNCTION)
        == THREE_TYPE_EPISTEMIC_STATUS
    )
    assert THREE_JUNCTION_TYPES == (IMBRICATION, CHROMATIC_JUNCTION, JUXTAPOSITION)
    for kind, status in PIVOT_TYPE_EPISTEMIC_STATUSES.items():
        assert status == THREE_TYPE_EPISTEMIC_STATUS
        assert pivot_type_epistemic_status(kind) == THREE_TYPE_EPISTEMIC_STATUS
    for kind, status in JUNCTION_TYPE_EPISTEMIC_STATUSES.items():
        assert status == THREE_TYPE_EPISTEMIC_STATUS
        assert junction_type_epistemic_status(kind) == THREE_TYPE_EPISTEMIC_STATUS

    pivots = [
        analyze_pivot("Am7", C_MAJOR, G_MAJOR),
        analyze_pivot("C", C_MAJOR, C_MINOR),
        analyze_pivot("D7", C_MAJOR, G_MAJOR),
        analyze_pivot("Bb", C_MAJOR, B_FLAT_MAJOR),
        analyze_pivot("F", C_MAJOR, G_MAJOR),
        analyze_pivot("Bb", C_MAJOR, G_MAJOR),
    ]
    assert {p.kind for p in pivots} == set(PIVOT_TYPE_EPISTEMIC_STATUSES)
    for pivot in pivots:
        assert pivot.epistemic_status == THREE_TYPE_EPISTEMIC_STATUS
        assert pivot.as_dict()["epistemic_status"] == THREE_TYPE_EPISTEMIC_STATUS

    junctions = [
        analyze_junction(
            ["C", "F", "Am7", "D7", "G"], 3, C_MAJOR, G_MAJOR
        ),
        analyze_junction(
            ["C", "F", "D7", "G"], 2, C_MAJOR, G_MAJOR, span=0
        ),
        analyze_junction(
            ["C", "F", "G", "C", "Bb", "Eb", "Bb"], 4, C_MAJOR, B_FLAT_MAJOR, span=0
        ),
        analyze_junction(["C", "F", "Bb"], 2, C_MAJOR, G_MAJOR, span=0),
    ]
    # Les instances produites couvrent les types hors enharmonique (cas de
    # réécriture exacte testé séparément) et restent toutes dans la table.
    assert {j.kind for j in junctions} <= set(JUNCTION_TYPE_EPISTEMIC_STATUSES)
    assert {j.kind for j in junctions} == {
        IMBRICATION,
        CHROMATIC_JUNCTION,
        JUXTAPOSITION,
        UNDETERMINED_JUNCTION,
    }
    for junction in junctions:
        assert junction.epistemic_status == THREE_TYPE_EPISTEMIC_STATUS
        assert junction.as_dict()["epistemic_status"] == THREE_TYPE_EPISTEMIC_STATUS
        if junction.pivot is not None:
            assert junction.pivot.epistemic_status == THREE_TYPE_EPISTEMIC_STATUS


def test_junction_type_contract_is_structured_for_h35():
    report = example_report()
    contract = junction_type_contract(report)
    assert contract["contract"] == "three_type_junction_contract"
    assert contract["version"] == 1
    assert contract["report_status"] == report.status
    assert contract["epistemic_status"] == THREE_TYPE_EPISTEMIC_STATUS
    assert contract["historical_certification"] == "non établie"
    assert contract["perceptual_typing"] == "non évalué"
    assert contract["pivot_type_statuses"] == PIVOT_TYPE_EPISTEMIC_STATUSES
    assert contract["junction_type_statuses"] == JUNCTION_TYPE_EPISTEMIC_STATUSES

    three_types = contract["three_types"]
    assert [entry["kind"] for entry in three_types] == list(THREE_JUNCTION_TYPES)
    by_kind = {entry["kind"]: entry for entry in three_types}
    assert set(by_kind[IMBRICATION]["pivot_kinds"]) == {COMMON_CHORD, PARTIAL_PIVOT}
    assert by_kind[CHROMATIC_JUNCTION]["pivot_kinds"] == [APPLIED_DOMINANT]
    assert by_kind[JUXTAPOSITION]["pivot_kinds"] == [ABRUPT_ENTRY]
    for entry in three_types:
        assert entry["epistemic_status"] == THREE_TYPE_EPISTEMIC_STATUS
        assert entry["boundaries"] == [
            j.boundary for j in report.junctions if j.kind == entry["kind"]
        ]
    assert by_kind[IMBRICATION]["boundaries"] == [8, 19]
    assert by_kind[CHROMATIC_JUNCTION]["boundaries"] == [14]
    assert by_kind[JUXTAPOSITION]["boundaries"] == []

    assert contract["region_boundaries"] == list(
        report.form_alignment.region_boundaries
    )
    assert contract["regions"] == [r.as_dict() for r in report.work.regions]
    assert contract["form_alignment"] == report.form_alignment.as_dict()
    assert contract["junctions"] == [j.as_dict() for j in report.junctions]
    for item in contract["junctions"]:
        assert item["epistemic_status"] == THREE_TYPE_EPISTEMIC_STATUS

    # Aucun niveau d'installation Beaudet n'est produit par le contrat.
    def keys(node):
        if isinstance(node, dict):
            for key, value in node.items():
                yield key
                yield from keys(value)
        elif isinstance(node, list):
            for value in node:
                yield from keys(value)

    assert not any("installation" in key.lower() for key in keys(contract))


def test_example_report_rendering_shows_uncertified_statuses():
    report = example_report()
    text = "\n".join(report.lines())
    assert THREE_TYPE_EPISTEMIC_STATUS in text
    assert "certification historique : non établie" in text
    assert "typage perceptif : non évalué" in text
    assert "imbrication" in text
    assert "chromatic_junction" in text
    assert report.as_dict()["epistemic_status"] == THREE_TYPE_EPISTEMIC_STATUS
    contract = junction_type_contract(report)
    assert contract["epistemic_status"] in text


def test_junction_contract_is_exported_from_tonal_package():
    from anamu import tonal

    for name in (
        "junction_type_contract",
        "pivot_type_epistemic_status",
        "junction_type_epistemic_status",
        "THREE_TYPE_EPISTEMIC_STATUS",
        "THREE_JUNCTION_TYPES",
        "HISTORICAL_CERTIFICATION",
        "PERCEPTUAL_TYPING",
        "PIVOT_TYPE_EPISTEMIC_STATUSES",
        "JUNCTION_TYPE_EPISTEMIC_STATUSES",
        "PivotReading",
        "Junction",
        "analyze_modulation",
        "example_report",
    ):
        assert name in tonal.__all__, name
        assert hasattr(tonal, name), name
    assert tonal.junction_type_contract is junction_type_contract
    assert tonal.THREE_TYPE_EPISTEMIC_STATUS == THREE_TYPE_EPISTEMIC_STATUS


# --------------------------------------------------------------------------- #
# Jonctions enharmoniques à la frontière — H06/H12
# --------------------------------------------------------------------------- #


def test_enharmonic_pair_gb_f_sharp_is_exact_and_visible():
    pivot = analyze_pivot("Ab7", C_MINOR, D_FLAT_MAJOR)
    assert pivot.enharmonic is not None
    assert pivot.enharmonic.pair_names == (("Gb", "F#"),)
    assert [p.name for p in pivot.enharmonic.literal_pitches] == ["Ab", "C", "Eb", "Gb"]
    assert [p.name for p in pivot.enharmonic.rewritten_pitches] == ["Ab", "C", "Eb", "F#"]
    assert pivot.enharmonic.exact
    assert pivot.enharmonic.pitch_classes == frozenset({0, 3, 6, 8})
    payload = pivot.as_dict()
    assert payload["enharmonic"]["pairs"] == [["Gb", "F#"]]
    assert payload["enharmonic"]["pitch_classes"] == [0, 3, 6, 8]
    assert any("Gb→F#" in item for item in pivot.evidence)


def test_enharmonic_reading_sits_beside_applied_dominant_without_pivot():
    pivot = analyze_pivot("Ab7", C_MINOR, D_FLAT_MAJOR)
    # Lecture dominante appliquée conservée (V7 du centre d'arrivée)…
    assert pivot.kind == APPLIED_DOMINANT
    assert pivot.labels == ("bVI7", "V7")
    assert pivot.target_reading.status == "observed"
    # …à côté de la lecture enharmonique, sans pivot diatonique fabriqué.
    assert pivot.enharmonic is not None
    assert not pivot.is_pivot
    assert not pivot.observed_in_both
    assert pivot.kind not in (COMMON_CHORD, PARTIAL_PIVOT)
    assert pivot_kind_label(pivot.kind).startswith("jonction chromatique")


def test_enharmonic_type_is_explicitly_not_certified():
    pivot = analyze_pivot("Ab7", C_MINOR, D_FLAT_MAJOR)
    assert pivot.enharmonic is not None
    assert pivot.enharmonic.epistemic_status == EPISTEMIC_STATUS
    assert "non certifié" in pivot.enharmonic.epistemic_status
    assert pivot.as_dict()["enharmonic"]["epistemic_status"] == EPISTEMIC_STATUS
    assert ENHARMONIC_JUNCTION == "enharmonic_junction"
    assert "non certifiée" in junction_kind_label(ENHARMONIC_JUNCTION)


def test_enharmonic_junction_at_boundary_with_repeated_db_supports():
    chords = ["Cm", "Eb", "Ab7", "Db", "Ab7", "Db"]
    junction = analyze_junction(chords, 2, C_MINOR, D_FLAT_MAJOR, span=1)
    # Le typage existant prime (dominante appliquée) ; la lecture enharmonique
    # est exposée à côté, sans pivot commun fabriqué.
    assert junction.kind == CHROMATIC_JUNCTION
    assert junction.junction_frame == 2
    assert junction.pivot is not None
    assert junction.pivot.kind == APPLIED_DOMINANT
    assert junction.pivot.labels == ("bVI7", "V7")
    assert junction.enharmonic is not None
    assert junction.enharmonic.pair_names == (("Gb", "F#"),)
    payload = junction.as_dict()
    assert payload["enharmonic"]["pairs"] == [["Gb", "F#"]]
    assert payload["pivot"]["kind"] == APPLIED_DOMINANT


def test_no_enharmonic_rewriting_keeps_undetermined_junction():
    pivot = analyze_pivot("Bb", C_MAJOR, G_MAJOR)
    assert pivot.enharmonic is None
    junction = analyze_junction(["C", "F", "Bb"], 2, C_MAJOR, G_MAJOR)
    assert junction.kind == UNDETERMINED_JUNCTION
    assert junction.pivot is None
    assert junction.enharmonic is None


def test_no_enharmonic_when_common_reading_exists():
    pivot = analyze_pivot("Ab", C_MINOR, D_FLAT_MAJOR)
    assert pivot.kind == COMMON_CHORD
    assert pivot.enharmonic is None


def test_no_enharmonic_when_source_already_reads_the_chord():
    # D7 est déjà lu côté départ (V7/V en do majeur) : la frontière est déjà
    # expliquée chromatiquement, aucune réécriture n'est fabriquée.
    pivot = analyze_pivot("D7", C_MAJOR, G_MAJOR)
    assert pivot.kind == APPLIED_DOMINANT
    assert pivot.labels == ("V7/V", "V7")
    assert pivot.enharmonic is None
    junction = analyze_junction(["C", "F", "D7", "G"], 2, C_MAJOR, G_MAJOR, span=0)
    assert junction.kind == CHROMATIC_JUNCTION
    assert junction.enharmonic is None


def test_existing_types_and_priority_unchanged_without_enharmonic_case():
    assert analyze_pivot("Am7", C_MAJOR, G_MAJOR).kind == COMMON_CHORD
    assert analyze_pivot("C", C_MAJOR, C_MINOR).kind == PARTIAL_PIVOT
    assert analyze_pivot("Bb", C_MAJOR, (10, "major")).kind == ABRUPT_ENTRY
    assert analyze_pivot("E7", C_MAJOR, A_MINOR).enharmonic is None
    imbrication = analyze_junction(
        ["C", "F", "Am7", "D7", "G"], 3, C_MAJOR, G_MAJOR
    )
    assert imbrication.kind == IMBRICATION
    juxtaposition = analyze_junction(
        ["C", "F", "G", "C", "Bb", "Eb", "Bb"], 4, C_MAJOR, (10, "major")
    )
    assert juxtaposition.kind == JUXTAPOSITION
    assert juxtaposition.pivot is not None
    assert juxtaposition.pivot.kind == ABRUPT_ENTRY


def test_no_augmented_sixth_category_is_produced():
    pivot = analyze_pivot("Ab7", C_MINOR, D_FLAT_MAJOR)
    junction = analyze_junction(
        ["Cm", "Eb", "Ab7", "Db"], 2, C_MINOR, D_FLAT_MAJOR, span=1
    )
    banned = ("aug6", "Ger", "It+", "Fr+", "sixte augmentée", "italienne", "allemande")
    for obj in (pivot, junction):
        text = repr(obj.as_dict()).lower()
        for marker in banned:
            assert marker.lower() not in text
    assert pivot.kind == APPLIED_DOMINANT
    assert junction.kind == CHROMATIC_JUNCTION
