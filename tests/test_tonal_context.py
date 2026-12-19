"""Contexte de tonalité : centres concurrents, hiérarchie, régions et pivots."""

import json

import pytest

from anamu.tonal.context import (
    analyze_chords,
    analyze_work,
    candidate_centers,
    center_name,
)


def modulation_progression() -> list[str]:
    """C majeur puis G majeur, avec une dominante secondaire à la jonction."""
    return [
        "C",
        "Am",
        "F",
        "G7",
        "C",
        "G",
        "Am",
        "D7",
        "G",
        "D7",
        "G",
    ]


def test_candidate_search_is_bounded():
    centers = candidate_centers()
    assert len(centers) == 24
    assert (0, "major") in centers and (11, "natural_minor") in centers


def test_no_data_is_explicit():
    empty = analyze_chords([])
    assert empty.no_data
    assert empty.best() is None
    assert empty.hierarchy == ()
    work = analyze_work([])
    assert work.status == "no_data"
    assert work.regions == () and work.pivots == ()


def test_single_chord_never_forces_a_center():
    context = analyze_chords(["C"])
    assert context.best() is None
    assert context.status == "inconclusive"
    assert len(context.hierarchy) == 24


def test_hierarchy_keeps_the_cadential_center_first():
    context = analyze_chords(["C", "G7", "C"])
    best = context.best()
    assert best is not None
    assert best.name == "C/major"
    assert best.observed == 3
    assert best.cadences == 1
    assert best.evidence[0] == "I"
    assert context.status == "supported"
    concurrent = context.concurrent()
    assert {c.name for c in concurrent} >= {"C/major", "A/natural_minor"}


def test_relative_major_minor_stay_concurrent():
    context = analyze_chords(["Am", "F", "C", "G", "Am"])
    assert context.status == "inconclusive"
    assert context.best() is None
    top_two = context.hierarchy[:2]
    assert {c.name for c in top_two} == {"C/major", "A/natural_minor"}
    assert all(c.observed == 5 for c in top_two)
    assert len(context.hierarchy) == 24


def test_borrowed_chord_remains_visible_as_a_concurrent_center():
    context = analyze_chords(["C", "Fm", "G7", "C"])
    assert context.best() is not None and context.best().name == "C/major"
    parallel = next(c for c in context.hierarchy if c.name == "C/natural_minor")
    assert parallel.observed >= 1
    assert "iv" in parallel.evidence


def test_concurrent_readings_are_returned_for_a_chord():
    context = analyze_chords(["C", "G7", "C"])
    labels = [reading.label for reading in context.readings("Am")]
    assert "vi" in labels
    assert "i" in labels
    assert len(labels) >= 2


def test_work_regions_follow_the_modulation():
    work = analyze_work(modulation_progression())
    supported = [region for region in work.regions if region.status == "supported"]
    labels = [region.label for region in supported]
    assert "C/major" in labels
    assert "G/major" in labels
    assert work.center_at(5) == (0, "major")
    assert work.center_at(9) == (7, "major")
    assert work.center_at(0) is None
    assert work.status == "supported"


def test_pivot_is_reported_only_when_observed():
    work = analyze_work(modulation_progression())
    assert len(work.pivots) == 1
    pivot = work.pivots[0]
    assert pivot.status == "pivot_candidate"
    assert pivot.frame_index == 8
    assert pivot.labels == ("C/major", "G/major")
    assert pivot.evidence == ("G",)


def test_absent_pivot_is_declared_absent():
    work = analyze_work(
        ["C", "G7", "C", "C", "C", "Eb", "Ab", "Bb", "Eb", "Ab", "Eb"]
    )
    anchored = [r for r in work.regions if r.status == "supported"]
    assert {r.label for r in anchored} == {"C/major", "Eb/major"}
    assert len(work.pivots) == 1
    assert work.pivots[0].status == "no_pivot_observed"
    assert work.pivots[0].frame_index is None


def test_readings_at_expose_concurrent_functions_on_a_junction():
    work = analyze_work(modulation_progression())
    readings = work.readings_at(8)
    by_center = {reading.center_name: (reading.label, reading.function_name) for reading in readings}
    assert by_center["C/major"][0] == "V"
    assert by_center["C/major"][1] == "DOMINANT"
    assert by_center["G/major"][0] == "I"
    assert by_center["G/major"][1] == "TONIC"


def test_window_must_be_positive():
    with pytest.raises(ValueError):
        analyze_work(["C", "G7"], window=0)


def test_analysis_is_deterministic_and_serializable():
    progression = modulation_progression()
    first = analyze_work(progression)
    second = analyze_work(progression)
    assert first == second
    payload = json.dumps(first.as_dict(), ensure_ascii=False)
    assert '"C/major"' in payload
    assert json.loads(payload)["status"] == "supported"


def test_center_names_use_usual_key_spellings():
    assert center_name(0, "major") == "C/major"
    assert center_name(10, "major") == "Bb/major"
    assert center_name(3, "major") == "Eb/major"
    assert center_name(6, "major") == "F#/major"
    assert center_name(8, "natural_minor") == "Ab/natural_minor"


def test_frame_analysis_exposes_its_supported_centers():
    work = analyze_work(modulation_progression())
    frame = work.frames[8]
    assert (0, "major") in frame.supported
    assert (7, "major") in frame.supported
    assert frame.supports((0, "major"))
    assert not frame.supports((1, "major"))
    # une seule trame reste indécise : plusieurs centres expliquent l'accord
    assert frame.status == "inconclusive"
    assert frame.as_dict()["best"] is None
    assert {"C/major", "G/major"} <= set(frame.as_dict()["supported"])