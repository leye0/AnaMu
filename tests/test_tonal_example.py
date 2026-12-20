"""Parcours d'exemple : `python -m anamu.tonal` et rapport sérialisable."""

import json

from anamu.tonal.example import (
    BORROWING_EXAMPLES,
    WORK_PROGRESSION,
    borrowings_walkthrough,
    main,
    render,
    render_borrowings,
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


# ---------------------------------------------------------------------------
# Mode emprunts (H09) : --borrowings sur BorrowingReport, sans classification ajoutée
# ---------------------------------------------------------------------------


def _borrowing_example(label_fragment):
    report = borrowings_walkthrough()
    for (label, _prog, _tonic, _mode), example in zip(
        BORROWING_EXAMPLES, report.reports, strict=True
    ):
        if label_fragment in label:
            return example
    raise AssertionError(label_fragment)


def test_borrowings_mode_shows_attested_windows():
    text = render_borrowings(borrowings_walkthrough())
    assert "Fm     borrowing [supported] iv" in text
    assert "Ab     borrowing [supported] bVI" in text
    assert "D      applied [supported]" in text
    assert "undetermined [inconclusive]" in text
    assert "centre : — (inconclusive)" in text


def test_borrowings_mode_counts_have_no_fabricated_borrowing():
    report = borrowings_walkthrough()
    payload = report.as_dict()
    json.dumps(payload, ensure_ascii=False)
    assert payload["borrowing"] >= 1
    assert payload["modulation"] == 0
    assert payload["counts"].get("borrowing", 0) >= 1
    assert payload["counts"].get("modulation", 0) == 0
    minor = _borrowing_example("mineur sans emprunt")
    assert minor.counts().get("borrowing", 0) == 0
    assert minor.counts().get("modulation", 0) == 0
    indecis = _borrowing_example("contexte indécis")
    assert indecis.home_tonic is None
    assert all(e.primary.phenomenon == "undetermined" for e in indecis.events)


def test_borrowings_mode_is_deterministic():
    first = render_borrowings(borrowings_walkthrough())
    second = render_borrowings(borrowings_walkthrough())
    assert first == second
    assert borrowings_walkthrough() == borrowings_walkthrough()


def test_main_borrowings_returns_zero_and_prints(capsys):
    assert main(["--borrowings"]) == 0
    readable = capsys.readouterr().out
    assert "borrowing [supported] iv" in readable
    assert "borrowing [supported] bVI" in readable
    assert main(["--borrowings", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["borrowing"] >= 1
    assert payload["modulation"] == 0
    assert {ex["label"] for ex in payload["examples"]} == {
        label for label, _p, _t, _m in BORROWING_EXAMPLES
    }


def test_default_walkthrough_unchanged_by_borrowings_mode():
    before = walkthrough()
    borrowings_walkthrough()
    after = walkthrough()
    assert after == before
    assert after.chords == WORK_PROGRESSION
    assert len(after.chords) == 19
    assert "Parcours tonal — 19 accords" in render(after)
