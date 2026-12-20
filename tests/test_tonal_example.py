"""Parcours d'exemple : `python -m anamu.tonal` et rapport sérialisable."""

import json

from anamu.tonal.example import (
    WORK_PROGRESSION,
    main,
    render,
    walkthrough,
)


def test_default_work_is_the_ternary_example():
    report = walkthrough()
    assert report.chords == WORK_PROGRESSION
    assert len(report.chords) == 19


def test_walkthrough_reports_regions_pivots_and_hierarchy():
    report = walkthrough()
    labels = [region.label for region in report.analysis.regions]
    assert "C/major" in labels and "G/major" in labels
    assert report.analysis.status == "supported"
    assert report.analysis.hierarchy[0].name == "C/major"
    assert report.closing_cadence is True


def test_unresolved_frames_are_those_without_a_region_center():
    report = walkthrough()
    assert report.unresolved_frames == (0, 1, 2, 3, 12, 13)
    for index in report.unresolved_frames:
        assert report.analysis.center_at(index) is None


def test_junction_readings_keep_both_centers_alive():
    report = walkthrough()
    assert report.junctions
    first = report.junctions[0]
    assert first.chord == "G"
    by_center = {reading.center_name: reading for reading in first.readings}
    assert by_center["C/major"].label == "V"
    assert by_center["C/major"].function_name == "DOMINANT"
    assert by_center["G/major"].label == "I"
    assert by_center["G/major"].function_name == "TONIC"
    assert all(reading.status == "observed" for reading in first.readings)


def test_render_is_explicit_about_what_stays_undecided():
    text = render(walkthrough())
    assert "Parcours tonal — 19 accords" in text
    assert "Régions" in text and "Pivots" in text
    assert "C/major ↔ G/major" in text
    assert "trames indécises : 0, 1, 2, 3, 12, 13" in text
    assert "cadence finale observée : oui" in text
    assert "aucun degré n'est fabriqué" in text
    assert "A — exposition en do majeur" in text


def test_report_is_deterministic_and_serializable():
    first = walkthrough()
    second = walkthrough()
    assert first == second
    payload = json.dumps(first.as_dict(), ensure_ascii=False)
    restored = json.loads(payload)
    assert restored["closing_cadence"] is True
    assert restored["analysis"]["status"] == "supported"
    assert restored["junctions"][0]["chord"] == "G"


def test_custom_progression_is_accepted():
    report = walkthrough(["C", "G7", "C"])
    assert report.chords == ("C", "G7", "C")
    assert report.closing_cadence is True
    text = render(report)
    assert "Parcours tonal — 3 accords" in text
    assert "Sections de l'exemple" not in text


def test_main_returns_zero_and_prints(capsys):
    assert main([]) == 0
    readable = capsys.readouterr().out
    assert "Hiérarchie globale" in readable
    assert main(["--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["chords"][0] == "C"
