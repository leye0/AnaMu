"""Parcours narratif : trames, régions, transitions, cadences et rendu textuel."""

import json

import pytest

from anamu.tonal.journey import analyze_journey, describe_journey


def modulation_progression() -> list[str]:
    return [
        "C", "Am", "F", "G7", "C",
        "G", "Am", "D7", "G",
        "D7", "G",
    ]


def full_form_progression() -> list[str]:
    return [
        "C", "G/B", "Am", "G", "F", "C/E", "Dm7", "G7",
        "C", "Am", "F", "G7", "C",
        "Am", "D7", "G", "D7", "G",
        "Em", "Am", "D7", "G", "G",
        "G", "D7", "G", "C",
        "Am", "F", "G7", "C",
    ]


def test_empty_journey_is_explicit():
    report = analyze_journey([])
    assert report.no_data
    assert report.steps == () and report.regions == ()
    assert report.summary() == "aucune donnée"
    assert "régions" in describe_journey([])


def test_steps_carry_concurrent_readings_and_functions():
    report = analyze_journey(modulation_progression())
    assert len(report.steps) == 11
    junction = report.steps[8]
    assert junction.chord == "G"
    labels = {reading.center_name: reading for reading in junction.readings}
    assert labels["C/major"].label == "V"
    assert labels["C/major"].function_name == "DOMINANT"
    assert labels["G/major"].label == "I"
    assert labels["G/major"].function_name == "TONIC"
    assert junction.pivot_frame


def test_cadences_are_credited_only_after_a_tonic_was_observed():
    report = analyze_journey(["G7", "C", "G7", "C"])
    centers = {center for _, center in report.cadences}
    assert "C/major" in centers
    indices = [index for index, center in report.cadences if center == "C/major"]
    assert 3 in indices
    # la première paire V7–I n'installe pas à elle seule un centre crédité
    assert all(step.index != 1 or not step.closes_cadence for step in report.steps)


def test_deceptive_arrival_is_not_a_cadence():
    report = analyze_journey(["C", "G7", "Am", "G7", "Am"])
    assert report.cadences == ()


def test_closing_cadence_flags_land_on_the_tonic_frame():
    report = analyze_journey(["C", "Am", "F", "G7", "C"])
    closing = [step for step in report.steps if step.closes_cadence]
    assert [step.index for step in closing] == [4]
    assert closing[0].primary_label == "I"
    assert closing[0].region_center == "C/major"


def test_transitions_report_pivots_and_absent_pivots():
    observed = analyze_journey(modulation_progression())
    assert len(observed.transitions) == 1
    transition = observed.transitions[0]
    assert transition.status == "pivot_candidate"
    assert transition.pivot_frame_index == 8
    assert transition.label == "C/major → G/major"
    assert transition.evidence == ("G",)

    abrupt = analyze_journey(
        ["C", "G7", "C", "C", "C", "Eb", "Ab", "Bb", "Eb", "Ab", "Eb"]
    )
    assert len(abrupt.transitions) == 1
    assert abrupt.transitions[0].status == "no_pivot_observed"
    assert abrupt.transitions[0].pivot_frame_index is None


def test_full_form_walks_three_regions_with_two_pivots():
    report = analyze_journey(full_form_progression())
    anchored = [region for region in report.regions if region.status == "supported"]
    labels = [region.label for region in anchored]
    assert labels[0] == "C/major"
    assert "G/major" in labels
    assert labels[-1] == "C/major"
    assert len(report.observed_pivots) == 2
    assert {t.from_center for t in report.transitions} == {"C/major", "G/major"}
    assert report.status == "supported"
    assert report.leading_center == "C/major"
    assert report.work.center_at(0) is None
    assert report.work.center_at(9) == (0, "major")


def test_steps_never_force_a_center_on_a_lone_ambiguous_frame():
    report = analyze_journey(["C"])
    step = report.steps[0]
    assert step.region_center is None
    assert step.primary is None
    assert step.primary_label == "—"
    assert step.status == "inconclusive"
    assert len(step.readings) >= 2


def test_summary_and_lines_are_deterministic_text():
    progression = full_form_progression()
    report = analyze_journey(progression)
    first = "\n".join(report.lines())
    second = "\n".join(analyze_journey(progression).lines())
    assert first == second
    assert describe_journey(progression) == first
    assert "<cadence>" in first or "cadence" in first
    assert "-- transitions --" in first
    assert "C/major → G/major" in first
    summary = report.summary()
    assert "trames" in summary
    assert "centre global : C/major" in summary


def test_report_is_serializable_and_stable():
    report = analyze_journey(modulation_progression())
    payload = json.dumps(report.as_dict(), ensure_ascii=False)
    restored = json.loads(payload)
    assert restored["status"] == "supported"
    # l'œuvre se termine en G : le centre global est G, sans effacer C
    assert restored["leading_center"] == "G/major"
    assert [c["name"] for c in restored["hierarchy"][:2]] == ["G/major", "C/major"]
    assert restored["steps"][8]["pivot_frame"] is True
    assert restored["cadences"]


def test_window_still_required_positive():
    with pytest.raises(ValueError):
        analyze_journey(["C", "G7"], window=0)


def test_custom_center_set_is_respected():
    report = analyze_journey(
        ["C", "Am", "F", "G7", "C"],
        centers=((0, "major"), (9, "natural_minor")),
    )
    assert all(
        reading.center_name in {"C/major", "A/natural_minor"}
        for step in report.steps
        for reading in step.readings
    )
    assert report.leading_center == "C/major"


def test_modal_center_is_walked_without_major_minor_default():
    report = analyze_journey(
        ["Dm", "Em", "G", "Dm", "Em", "A", "Dm"],
        centers=((2, "dorian"), (2, "natural_minor")),
    )
    assert report.status == "supported"
    assert report.leading_center == "D/dorian"
    assert {score.name for score in report.hierarchy} == {"D/dorian", "D/natural_minor"}
    regional = [step for step in report.steps if step.region_center == "D/dorian"]
    assert regional
    assert all(step.region_center == "D/dorian" for step in regional)
    assert "i" in [step.primary_label for step in regional]
    assert ("cadence", "D/dorian") in [
        (step.index, step.region_center) for step in report.steps if step.closes_cadence
    ] or any(step.closes_cadence for step in report.steps)


def test_secondary_dominant_label_names_its_target():
    report = analyze_journey(["C", "Am", "D7", "G7", "C"], centers=((0, "major"),))
    labels = [step.primary_label for step in report.steps]
    assert labels == ["I", "vi", "V7/V", "V7", "I"]
    step = report.steps[2]
    assert step.primary.status == "tonicization_candidate"
    assert step.primary.function_name == "TONICIZATION"
    assert "V7/V" in describe_journey(["C", "Am", "D7", "G7", "C"], centers=((0, "major"),))


def test_tonicization_target_in_minor_uses_relative_roman():
    report = analyze_journey(["Am", "D7", "G", "E7", "Am"], centers=((9, "natural_minor"),))
    labels = [step.primary_label for step in report.steps]
    assert labels == ["i", "V7/bVII", "bVII", "V7/i", "i"]
    assert report.cadences


def test_sus_chord_is_read_with_its_own_quality():
    report = analyze_journey(["C", "G7", "C", "Fsus4", "F", "G7", "C"], centers=((0, "major"),))
    labels = [step.primary_label for step in report.steps]
    assert "IVsus4" in labels
    assert report.cadences
    assert [step.index for step in report.steps if step.closes_cadence] == [2, 6]


def test_picardy_tonic_arrival_counts_as_cadence():
    report = analyze_journey(["Am", "E7", "A", "E7", "A"], centers=((9, "harmonic_minor"),))
    assert any(step.closes_cadence for step in report.steps)
